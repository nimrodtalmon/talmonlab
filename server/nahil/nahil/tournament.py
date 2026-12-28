"""The tournament between work constitutions, and the amendment search.

run(...)      every constitution on every task, with the "one phone alone" baselines.
evolve(...)   hill climbing over neighbouring constitutions (amendments).

Both take the engine's run_job and the model as arguments, so they can be tested with
stubs. Command line:

  python -m nahil.tournament --read 20 --opinion 20 --seed 1 --out results.json
      --urls qwen3.5-0.8b=http://127.0.0.1:6202,gemma-4-e2b=http://127.0.0.1:6203
      [--fake] [--cache cache.db] [--constitutions fast,board] [--evolve board --rounds 3]
"""
import dataclasses
import hashlib
import json
import os
import sys
import threading
import time

from .score import NOT_FOUND, _contains, gold_number, is_correct, normalise, numbers, wilson
from .types import Constitution

FORMAT = 1
ALONE = "alone"


def _plain(obj):
    """A dataclass as plain JSON data (tuples become lists, as they do in a saved file)."""
    return json.loads(json.dumps(dataclasses.asdict(obj)))


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def fingerprint(tasks):
    """A short digest of the tasks (ids, questions, documents, gold answers)."""
    h = hashlib.sha256()
    for t in tasks:
        parts = [t.id, t.kind, t.gold, t.job.question]
        parts += [d.id + "\x1e" + d.text for d in t.job.docs]
        h.update("\x1f".join(parts).encode("utf-8"))
        h.update(b"\x1d")
    return h.hexdigest()[:16]


def make_oracle(task):
    """The stand-in for the job's owner when the engine asks a person (ask_owner).

    It returns the first option that holds the gold answer. Failing that, for a question
    that needs several facts, the first option that holds one of them (task.meta
    ["support"], written by evalset). When the gold is NOT FOUND it returns the option
    that says so ("NOTHING") if there is one. Otherwise None.

    When the gold is a number and the facts are known, only the facts are looked for: a
    sum or a count is stated nowhere, and a small number alone ("2") is in many passages.
    """
    gold = normalise(task.gold)
    wanted = [a.split() for a in sorted({normalise(a) for a in [task.gold] + list(task.accept)}) if a]
    target = gold_number(task.gold)
    support = []
    for item in (getattr(task, "meta", None) or {}).get("support") or []:
        value = normalise(item[0]).split()
        sentence = normalise(item[1]).split()
        # The key words (an item, an event, a year) that the fact's own sentence states.
        keys = [k for k in (normalise(x).split() for x in item[2:]) if _contains(sentence, k)]
        number = gold_number(item[0])
        # A small number proves little on its own: it must come with its subject.
        loose = number is not None and abs(number) < 100
        support.append((value, set(sentence) - set(value), keys, loose))
    by_facts_only = bool(support) and target is not None

    def holds_fact(tokens):
        for value, words, keys, loose in support:
            if not value or not _contains(tokens, value):
                continue
            if not loose:
                return True
            if keys:
                if any(_contains(tokens, k) for k in keys):
                    return True
            elif words and 2 * len(words & set(tokens)) >= len(words):
                return True         # the sentence names no subject: most of its words
        return False

    def oracle(request):
        options = list((request or {}).get("options") or [])
        if gold == NOT_FOUND:
            for option in options:
                if normalise(option) == NOT_FOUND:
                    return option
            return None
        texts = [(option, normalise(option)) for option in options]
        texts = [(option, text.split()) for option, text in texts if text != NOT_FOUND]
        for option, tokens in texts:
            if by_facts_only:
                break
            if any(_contains(tokens, part) for part in wanted):
                return option
            if target is not None and any(abs(v - target) <= 1e-6 for v, _ in numbers(str(option))):
                return option
        for option, tokens in texts:
            if holds_fact(tokens):
                return option
        return None

    return oracle


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def _tally(records):
    n = len(records)
    k = sum(1 for r in records if r["correct"])
    return {"n": n, "correct": k, "accuracy": (k / n) if n else None}


def _split(records, field):
    groups = {}
    for r in records:
        groups.setdefault(str(r[field]), []).append(r)
    return {key: _tally(groups[key]) for key in sorted(groups)}


def _paired(swarm, alone):
    """Compare a constitution with the lone phone on the tasks both have done."""
    alone_by_task = {r["task"]: r for r in alone}
    pairs = [(r, alone_by_task[r["task"]]) for r in swarm if r["task"] in alone_by_task]
    n = len(pairs)
    if not n:
        return None
    s = sum(1 for a, b in pairs if a["correct"])
    o = sum(1 for a, b in pairs if b["correct"])
    return {
        "n": n,
        "swarm_accuracy": s / n,
        "alone_accuracy": o / n,
        "gain": (s - o) / n,
        "swarm_only": sum(1 for a, b in pairs if a["correct"] and not b["correct"]),
        "alone_only": sum(1 for a, b in pairs if b["correct"] and not a["correct"]),
        "both": sum(1 for a, b in pairs if a["correct"] and b["correct"]),
        "neither": sum(1 for a, b in pairs if not a["correct"] and not b["correct"]),
    }


def _row(name, kind, records):
    n = len(records)
    k = sum(1 for r in records if r["correct"])
    low, high = wilson(k, n)
    work = sum(r["work_s"] for r in records)
    statuses = {}
    for r in records:
        statuses[r["status"]] = statuses.get(r["status"], 0) + 1
    return {
        "name": name, "type": kind, "n": n, "correct": k,
        "accuracy": (k / n) if n else None,
        "wilson_low": low, "wilson_high": high,
        "mean_wait_s": _mean([r["wait_s"] for r in records]),
        "mean_work_s": _mean([r["work_s"] for r in records]),
        "wasted_fraction": (sum(r["wasted_s"] for r in records) / work) if work > 0 else 0.0,
        "human_per_job": _mean([r["human_questions"] for r in records]),
        "calls_per_job": _mean([r["calls"] for r in records]),
        "by_kind": _split(records, "kind"),
        "by_sub": _split(records, "sub"),
        "statuses": statuses,
    }


class _Tournament:
    """The records of one tournament: runs the jobs that are missing, saves, summarises."""

    def __init__(self, tasks, phones, model, run_job, seed=0, out_path=None, progress=None,
                 baselines=True, should_stop=None, alone=None, save_every_s=2.0,
                 keep_all=False, workers=1):
        self.tasks = list(tasks)
        self.workers = max(1, int(workers))   # tasks run side by side (each task's own jobs in order)
        self.phones = list(phones)
        self.model = model
        self.run_job = run_job
        self.seed = seed
        self.out_path = out_path
        self.progress = progress
        self.baselines = baselines
        self.should_stop = should_stop
        self.alone = alone if alone is not None else Constitution(name=ALONE)
        self.save_every_s = save_every_s
        self.keep_all = keep_all            # keep rows found in the file but not played now
        self.extra = {}                     # more top-level keys for the results (evolve)

        ids = [t.id for t in self.tasks]
        if len(set(ids)) != len(ids):
            raise ValueError("task ids must be unique")
        self.fingerprint = fingerprint(self.tasks)
        self.members = []
        self.phone_of = {}
        for p in self.phones:
            if p.owner not in self.phone_of:
                self.members.append(p.owner)
                self.phone_of[p.owner] = p
        if not self.members:
            raise ValueError("no phones")
        # Task i is asked by member i mod the number of members, for every constitution.
        self.owner_of = {t.id: self.members[i % len(self.members)] for i, t in enumerate(self.tasks)}

        self.defs = {}                      # constitutions played, by name
        self.order = []
        self.old_defs = {}                  # constitutions found in the file
        self.records = {}                   # (row, task id) -> record
        self.started = _now()
        self.finished = None
        self.stopped = False
        self.resumed = 0
        self._saved_at = 0.0
        self._load()

    # -- the file ---------------------------------------------------------

    def _load(self):
        """Take over the records of an earlier run with the same seed, tasks and phones."""
        if not self.out_path or not os.path.exists(self.out_path):
            return
        try:
            with open(self.out_path, encoding="utf-8") as f:
                old = json.load(f)
            meta = old["meta"]
            same = (meta.get("format") == FORMAT and meta.get("seed") == self.seed
                    and meta.get("task_ids") == [t.id for t in self.tasks]
                    and meta.get("tasks_fingerprint") == self.fingerprint
                    and meta.get("phones") == [_plain(p) for p in self.phones])
            if not same:
                return
            records = {(r["row"], r["task"]): r for r in old["tasks"]}
            defs = dict(meta.get("constitutions") or {})
            alone_same = meta.get("alone") == _plain(self.alone)
        except (OSError, ValueError, KeyError, TypeError):
            return
        for key, r in records.items():
            if (key[0] == ALONE or key[0].startswith(ALONE + "@")) and not alone_same:
                continue
            self.records[key] = r
        self.old_defs = defs
        self.resumed = len(self.records)
        self.started = meta.get("started") or self.started

    def save(self, force=False):
        if not self.out_path:
            return
        if not force and time.time() - self._saved_at < self.save_every_s:
            return
        tmp = self.out_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.results(), f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.out_path)
        self._saved_at = time.time()

    # -- running ----------------------------------------------------------

    def _drop(self, name):
        for key in [k for k in self.records if k[0] in (name, ALONE + "@" + name)]:
            del self.records[key]

    def _stop_now(self):
        return bool(self.should_stop is not None and self.should_stop())

    def _record(self, row, task, outcome, **more):
        owner = self.owner_of[task.id]
        record = {
            "row": row, "task": task.id, "kind": task.kind, "sub": getattr(task, "sub", ""),
            "owner": owner, "owner_class": self.phone_of[owner].strength,
            "gold": task.gold, "answer": outcome.answer,
            # A run cut by its deadline did not read the whole pile, so its "NOT FOUND"
            # is not earned: it is not counted as correct.
            "correct": bool(is_correct(outcome.answer, task))
                       and not (outcome.status == "deadline"
                                and str(task.gold).strip().upper() == "NOT FOUND"),
            "status": outcome.status,
            "wait_s": float(outcome.wait_s), "work_s": float(outcome.work_s),
            "wasted_s": float(outcome.wasted_s),
            "human_questions": int(outcome.human_questions), "calls": int(outcome.calls),
        }
        record.update(more)
        return record

    def _run(self, index, task, row, constitution):
        """Run one job and return its record (None if the run was stopped inside the job)."""
        owner = self.owner_of[task.id]
        job = dataclasses.replace(task.job, owner=owner)
        kwargs = {"seed": self.seed * 1000003 + index, "ask_owner": make_oracle(task)}
        if self.should_stop is not None:
            kwargs["should_stop"] = self.should_stop
        own_phone = [self.phone_of[owner]]
        more = {}
        if row == ALONE:
            outcome = self.run_job(job, self.alone, own_phone, self.model, **kwargs)
        elif row.startswith(ALONE + "@"):
            # The fair comparison: the owner's phone alone, given the swarm's waiting time.
            deadline = self.records[(constitution.name, task.id)]["wait_s"]
            free = self.records.get((ALONE, task.id))
            if free is not None and free["status"] == "done" and free["wait_s"] <= deadline:
                # The lone phone finishes in time anyway: the deadline changes nothing.
                record = dict(free)
                record.update(row=row, deadline_s=deadline, reused=True)
                return record
            more = {"deadline_s": deadline, "reused": False}
            outcome = self.run_job(job, self.alone, own_phone, self.model,
                                   deadline_s=deadline, **kwargs)
        else:
            outcome = self.run_job(job, constitution, self.phones, self.model, **kwargs)
        if outcome.status == "stopped" and self._stop_now():
            return None
        return self._record(row, task, outcome, **more)

    def play(self, constitutions):
        """Run every missing job of these constitutions. False if stopped before the end."""
        constitutions = list(constitutions)
        names = [c.name for c in constitutions]
        if len(set(names)) != len(names):
            raise ValueError("two constitutions have the same name")
        for c in constitutions:
            if self.baselines and (c.name == ALONE or c.name.startswith(ALONE + "@")):
                raise ValueError("the name %r is kept for the baselines" % c.name)
            new = _plain(c)
            old = self.defs.get(c.name, self.old_defs.get(c.name))
            if old is not None and old != new:
                self._drop(c.name)              # same name, other rules: start it again
            self.defs[c.name] = new
            if c.name not in self.order:
                self.order.append(c.name)

        per_task = []
        if self.baselines:
            per_task.append((ALONE, None))
        for c in constitutions:
            per_task.append((c.name, c))
            if self.baselines:
                per_task.append((ALONE + "@" + c.name, c))
        total = len(self.tasks) * len(per_task)
        done = 0
        self.finished = None
        self.stopped = False
        try:
            if self.workers > 1:
                if not self._play_side_by_side(per_task, total):
                    self.stopped = True
                    return False
                self.finished = _now()
                return True
            for index, task in enumerate(self.tasks):
                for row, c in per_task:
                    if (row, task.id) not in self.records:
                        record = None if self._stop_now() else self._run(index, task, row, c)
                        if record is None:
                            self.stopped = True
                            return False
                        self.records[(row, task.id)] = record
                        self.save()
                    done += 1
                    if self.progress is not None:
                        self.progress(done, total, row)
            self.finished = _now()
            return True
        finally:
            self.save(force=True)               # also when a job raised an error

    def _play_side_by_side(self, per_task, total):
        """Several tasks at once, each by one thread that runs its jobs in order (a baseline
        "alone@C" needs C's waiting time on the same task). The records are the same as in
        a run one by one, since every job's seed depends only on its task. False if stopped."""
        lock = threading.Lock()
        state = {"done": 0, "stopped": False, "error": None, "next": 0}

        def work():
            while True:
                with lock:
                    if state["stopped"] or state["error"] or state["next"] >= len(self.tasks):
                        return
                    index = state["next"]
                    state["next"] += 1
                task = self.tasks[index]
                for row, c in per_task:
                    with lock:
                        if state["stopped"] or state["error"]:
                            return
                        have = (row, task.id) in self.records
                    if not have:
                        try:
                            record = None if self._stop_now() else self._run(index, task, row, c)
                        except Exception as e:      # raised again in the caller's thread
                            with lock:
                                state["error"] = e
                            return
                        with lock:
                            if record is None:
                                state["stopped"] = True
                                return
                            self.records[(row, task.id)] = record
                            self.save()
                    with lock:
                        state["done"] += 1
                        if self.progress is not None:
                            self.progress(state["done"], total, row)

        threads = [threading.Thread(target=work, daemon=True) for _ in range(self.workers)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if state["error"] is not None:
            raise state["error"]
        return not state["stopped"]

    # -- summarising -------------------------------------------------------

    def _names(self):
        names = list(self.order)
        if self.keep_all:
            names += [n for n in sorted(self.old_defs) if n not in self.defs]
        return names

    def records_of(self, row):
        return [self.records[(row, t.id)] for t in self.tasks if (row, t.id) in self.records]

    def row(self, name):
        records = self.records_of(name)
        row = _row(name, "constitution", records)
        alone = self.records_of(ALONE + "@" + name)
        pair = _paired(records, alone)
        row["gain"] = pair["gain"] if pair else None
        row["swarm_only"] = pair["swarm_only"] if pair else None    # swarm right, alone wrong
        row["alone_only"] = pair["alone_only"] if pair else None    # alone right, swarm wrong
        row["paired"] = pair
        # The gain split by the sort of task (an early "NOT FOUND" is right on absent tasks).
        for field in ("kind", "sub"):
            gains = {}
            for key in sorted({str(r[field]) for r in records}):
                part = _paired([r for r in records if str(r[field]) == key], alone)
                gains[key] = part["gain"] if part else None
            row["gain_by_" + field] = gains
        return row

    def results(self):
        names = self._names()
        rows = [self.row(n) for n in names]
        kept = list(names)
        if self.records_of(ALONE):
            rows.append(_row(ALONE, "baseline", self.records_of(ALONE)))
            kept.append(ALONE)
        for n in names:
            records = self.records_of(ALONE + "@" + n)
            if records:
                rows.append(_row(ALONE + "@" + n, "baseline", records))
                kept.append(ALONE + "@" + n)

        by_class = {}
        for n in names:
            groups = {}
            for r in self.records_of(n):
                groups.setdefault(str(r["owner_class"]), []).append(r)
            alone = self.records_of(ALONE + "@" + n)
            by_class[n] = {}
            for cls in sorted(groups):
                entry = _tally(groups[cls])
                pair = _paired(groups[cls], alone)
                entry["alone_accuracy"] = pair["alone_accuracy"] if pair else None
                entry["gain"] = pair["gain"] if pair else None
                entry["swarm_only"] = pair["swarm_only"] if pair else None
                entry["alone_only"] = pair["alone_only"] if pair else None
                by_class[n][cls] = entry

        defs = {n: self.defs.get(n, self.old_defs.get(n)) for n in names}
        by_kind, by_sub = {}, {}
        for t in self.tasks:
            by_kind[t.kind] = by_kind.get(t.kind, 0) + 1
            sub = getattr(t, "sub", "")
            by_sub[sub] = by_sub.get(sub, 0) + 1
        tasks = [self.records[(row, t.id)] for t in self.tasks for row in kept
                 if (row, t.id) in self.records]
        meta = {
            "format": FORMAT, "seed": self.seed,
            "tasks": len(self.tasks), "tasks_by_kind": by_kind, "tasks_by_sub": by_sub,
            "task_ids": [t.id for t in self.tasks], "tasks_fingerprint": self.fingerprint,
            "phones": [_plain(p) for p in self.phones], "members": list(self.members),
            "constitutions": defs, "alone": _plain(self.alone), "baselines": self.baselines,
            "started": self.started, "finished": self.finished, "stopped": self.stopped,
            "resumed_records": self.resumed, "jobs_done": len(tasks),
        }
        hits = getattr(self.model, "hits", None)
        if isinstance(hits, (int, float)):
            meta["cache_hits"] = hits
        out = {"meta": meta, "rows": rows, "by_owner_class": by_class, "tasks": tasks}
        out.update(self.extra)
        return out


def run(constitutions, tasks, phones, model, run_job, *, seed=0, out_path=None, progress=None,
        baselines=True, should_stop=None, alone=None, save_every_s=2.0, workers=1, extra=None):
    """The tournament: every constitution on every task. Returns the results (JSON data).

    extra        more top-level keys for the results, for example how the tasks were made.

    workers      how many tasks run side by side (the model servers have several slots).

    run_job      the engine's run_job (see types.py).
    out_path     results are saved here as the run goes; a later run with the same seed,
                 tasks and phones picks up where this one stopped.
    progress     called as progress(done, total, row_name) after each job.
    baselines    also run "alone" (the asker's phone alone, no deadline) and, for each
                 constitution C, "alone@C" (the asker's phone alone, with C's waiting time
                 on that task as the deadline). The gain of C is measured against alone@C.
    should_stop  polled between jobs; True ends the run and keeps what is done.
    alone        the constitution of the lone phone (default: Constitution(name="alone")).
    """
    t = _Tournament(tasks, phones, model, run_job, seed=seed, out_path=out_path,
                    progress=progress, baselines=baselines, should_stop=should_stop,
                    alone=alone, save_every_s=save_every_s, workers=workers)
    t.extra.update(extra or {})
    t.play(constitutions)
    return t.results()


def _rules(constitution):
    d = _plain(constitution)
    d.pop("name", None)
    return d


def _objective(row, base_wait, wait_weight):
    accuracy = row["accuracy"] or 0.0
    if wait_weight and base_wait > 0:
        return accuracy - wait_weight * (row["mean_wait_s"] / base_wait)
    return accuracy


def evolve(start, tasks, phones, model, run_job, neighbours, *, rounds=3, wait_weight=0.0,
           seed=0, out_path=None, progress=None, should_stop=None, baselines=False,
           alone=None, save_every_s=2.0, workers=1):
    """Amendment search by hill climbing.

    In each round every neighbour of the current constitution (neighbours(c), from the
    core) is run on the tasks. objective = accuracy - wait_weight * (mean wait / mean wait
    of the start). The search moves to the best neighbour if it beats the current
    constitution, and stops otherwise.

    Returns the results of run() for every constitution tried, plus the key "evolve":
    {"trajectory": [{constitution, name, accuracy, mean_wait_s, objective, changed, round}],
     "tried": the same for every constitution tried, "best", "rounds_run", "stopped"}.
    """
    t = _Tournament(tasks, phones, model, run_job, seed=seed, out_path=out_path,
                    progress=progress, baselines=baselines, should_stop=should_stop,
                    alone=alone, save_every_s=save_every_s, keep_all=True, workers=workers)
    info = {"start": start.name, "rounds": rounds, "wait_weight": wait_weight,
            "trajectory": [], "tried": [], "best": start.name, "rounds_run": 0,
            "stopped": False}
    t.extra = {"evolve": info}
    seen = {}                       # rules (as JSON text) -> name
    base_wait = [0.0]

    def entry(c, round_no, parent, changed, change):
        row = t.row(c.name)
        return {"name": c.name, "constitution": _plain(c), "round": round_no, "parent": parent,
                "changed": changed, "change": change, "n": row["n"],
                "accuracy": row["accuracy"], "mean_wait_s": row["mean_wait_s"],
                "objective": _objective(row, base_wait[0], wait_weight)}

    seen[json.dumps(_rules(start), sort_keys=True)] = start.name
    if not t.play([start]):
        info["stopped"] = True
        return t.results()
    base_wait[0] = t.row(start.name)["mean_wait_s"]
    current = start
    here = entry(start, 0, None, None, None)
    info["tried"].append(here)
    info["trajectory"].append(here)

    for round_no in range(1, rounds + 1):
        fresh = []
        for nb in neighbours(current):
            rules = _rules(nb)
            key = json.dumps(rules, sort_keys=True)
            if key in seen:
                continue
            mine = _rules(current)
            fields = [f for f in sorted(rules) if rules[f] != mine.get(f)]
            change = ", ".join("%s=%s" % (f, rules[f]) for f in fields)
            name = "%s+%s" % (current.name, change)
            seen[key] = name
            fresh.append((dataclasses.replace(nb, name=name), ", ".join(fields), change))
        if not fresh:
            break
        finished = t.play([c for c, _, _ in fresh])
        if not finished:
            info["stopped"] = True
            break
        info["rounds_run"] = round_no
        entries = [entry(c, round_no, current.name, changed, change) for c, changed, change in fresh]
        info["tried"] += entries
        best = max(range(len(entries)), key=lambda i: (entries[i]["objective"], -i))
        if entries[best]["objective"] <= here["objective"] + 1e-12:
            break
        current, here = fresh[best][0], entries[best]
        info["trajectory"].append(here)
        info["best"] = current.name
    t.save(force=True)
    return t.results()


def _num(value, pattern="%.3f"):
    return "-" if value is None else pattern % value


def format_table(results):
    """The results as a plain-text table."""
    head = ["name", "n", "acc", "95% interval", "gain", "+swarm", "-swarm", "wait_s",
            "work_s", "wasted", "human/job", "calls/job"]
    lines = [head]
    for r in results.get("rows", []):
        pair = r.get("paired") or {}
        lines.append([
            r["name"], str(r["n"]), _num(r["accuracy"]),
            "[%.2f, %.2f]" % (r["wilson_low"], r["wilson_high"]),
            _num(r.get("gain"), "%+.3f"),
            "-" if "swarm_only" not in pair else str(pair["swarm_only"]),
            "-" if "alone_only" not in pair else str(pair["alone_only"]),
            "%.1f" % r["mean_wait_s"], "%.1f" % r["mean_work_s"],
            "%.2f" % r["wasted_fraction"], "%.2f" % r["human_per_job"],
            "%.1f" % r["calls_per_job"]])
    out = _columns(lines)
    out.append("")
    out.append("gain = accuracy minus the accuracy of the asker's phone alone in the same "
               "waiting time (alone@name).")
    out.append("+swarm / -swarm = tasks only the swarm got right / only the lone phone got right.")

    by_class = results.get("by_owner_class") or {}
    lines = [["name", "asker's phone class", "n", "acc", "alone acc", "gain"]]
    for name in by_class:
        for cls in sorted(by_class[name], key=lambda c: (len(c), c)):
            e = by_class[name][cls]
            lines.append([name, cls, str(e["n"]), _num(e["accuracy"]),
                          _num(e.get("alone_accuracy")), _num(e.get("gain"), "%+.3f")])
    if len(lines) > 1:
        out += ["", "By the strength of the asker's phone:"] + _columns(lines)

    evolved = results.get("evolve")
    if evolved:
        out += ["", "Amendment search from %s (%d rounds run%s):" % (
            evolved["start"], evolved["rounds_run"], ", stopped" if evolved.get("stopped") else "")]
        lines = [["round", "change", "acc", "wait_s", "objective"]]
        for e in evolved["trajectory"]:
            lines.append([str(e["round"]), e["change"] or "(start)", _num(e["accuracy"]),
                          "%.1f" % e["mean_wait_s"], _num(e["objective"])])
        out += _columns(lines)
        out.append("best: %s (%d constitutions tried)" % (evolved["best"], len(evolved["tried"])))
    return "\n".join(out)


def _columns(lines):
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    out = []
    for n, line in enumerate(lines):
        cells = [line[0].ljust(widths[0])] + [c.rjust(w) for c, w in zip(line[1:], widths[1:])]
        out.append("  ".join(cells).rstrip())
        if n == 0:
            out.append("  ".join("-" * w for w in widths))
    return out


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Tournament between work constitutions.")
    parser.add_argument("--read", type=int, default=20, help="number of read tasks")
    parser.add_argument("--opinion", type=int, default=20, help="number of opinion tasks")
    parser.add_argument("--docs", type=int, default=16, help="documents per read task")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", default=None, help="results file (JSON); a run resumes from it")
    parser.add_argument("--urls", default="", help="model=url,model=url (llama-server)")
    parser.add_argument("--fake", action="store_true", help="use FakeModel (no model servers)")
    parser.add_argument("--cache", default=None, help="file that caches model replies")
    parser.add_argument("--constitutions", default="", help="names of presets (default: all)")
    parser.add_argument("--no-baselines", action="store_true", help="skip the lone-phone runs")
    parser.add_argument("--evolve", default=None,
                        help="amendment search from this preset (runs no baselines)")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--wait-weight", type=float, default=0.0)
    args = parser.parse_args(argv)

    # The core is imported here, so that this module can be imported without it.
    from . import constitution as constitution_mod
    from . import engine, evalset
    from . import model as model_mod
    from . import phones as phones_mod

    presets = constitution_mod.PRESETS
    if not isinstance(presets, dict):
        presets = {c.name: c for c in presets}
    if args.fake:
        model = model_mod.FakeModel()
    elif args.urls:
        urls = dict(pair.split("=", 1) for pair in args.urls.split(",") if pair)
        model = model_mod.HttpModel(urls)
    else:
        parser.error("give --urls or --fake")
    if args.cache:
        model = model_mod.CachedModel(model, args.cache)

    tasks = evalset.generate_read(args.read, args.seed, docs_per_pile=args.docs)
    tasks += evalset.generate_opinion(args.opinion, args.seed)
    phones = phones_mod.default_population()
    alone = presets.get(ALONE)

    def progress(done, total, row):
        sys.stderr.write("\r%d/%d %-40s" % (done, total, row[:40]))
        sys.stderr.flush()

    def pick(name):
        if name not in presets:
            parser.error("unknown constitution %r; known: %s" % (name, ", ".join(sorted(presets))))
        return presets[name]

    if args.evolve:
        results = evolve(pick(args.evolve), tasks, phones, model, engine.run_job,
                         constitution_mod.neighbours, rounds=args.rounds,
                         wait_weight=args.wait_weight, seed=args.seed, out_path=args.out,
                         progress=progress, alone=alone)
    else:
        if args.constitutions:
            chosen = [pick(n) for n in args.constitutions.split(",") if n]
        else:
            chosen = [presets[n] for n in presets if n != ALONE]
        results = run(chosen, tasks, phones, model, engine.run_job, seed=args.seed,
                      out_path=args.out, progress=progress,
                      baselines=not args.no_baselines, alone=alone)
    sys.stderr.write("\n")
    print(format_table(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
