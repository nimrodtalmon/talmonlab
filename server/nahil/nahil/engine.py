"""The engine: runs one job under a work constitution, as a discrete-event simulation.

Time is simulated. A model call really runs when it starts, so its reply and its token
counts are known, and it then takes prompt_tokens / prefill + completion_tokens / decode
simulated seconds on its phone. A phone does one call at a time.

The work is a list of tasks. A task is one model call to be made: a copy of a piece
(extract a chunk, or answer the question), a check, a redo after a dispute, the plan, or
the merge. The loop starts every task that can start now, then jumps to the next moment
when something changes: a call ends, a phone vanishes in mid call, or a phone returns.
"""
import random
import hashlib
import re

from . import prompts
from .constitution import validate
from .jobs import chunks as cut_chunks
from .jobs import same_answer
from .phones import is_online, next_online, offline_since, online_until, strongest
from .types import Entry, Outcome

# The longest reply allowed for each kind of call, in tokens.
# The reply limit of each kind of call. An answer gets 1024: measured on 28 December 2026 on the
# 40 opinion tasks of seed 2, the mid model was cut before its "ANSWER:" line in 23 of 40
# replies at 256 tokens (17 right) and in 4 of 40 at 1024 (36 right). The phone's time is
# counted per token, so a long reply is paid for in waiting time, not hidden.
MAX_TOKENS = {"plan": 64, "extract": 96, "answer": 1024, "check": 12, "merge": 512}

# At most this many findings go into the merge prompt, so it fits a small model.
MAX_FINDINGS = 40

# The order in which waiting tasks are started: the lead's own calls, then checks and
# redos (finish what was begun), then fresh copies.
LEAD_FIRST, CHECK_NEXT, COPY_LAST = 0, 1, 2

_MAX_STEPS = 1000000


def call_seed(seed, piece, copy, attempt):
    """The seed of one model call. The same on every run and every platform."""
    text = "%s|%s|%s|%s" % (seed, piece, copy, attempt)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:4], "big") % (2 ** 31)


def _short(text, limit=300):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


class _Fail(Exception):
    """The job cannot go on. The text goes on the board."""


class _Task:
    """One model call to be made."""

    def __init__(self, seq, kind, ref, messages, temperature, seed, done, order):
        self.seq = seq
        self.kind = kind            # plan | extract | answer | check | merge
        self.ref = ref              # the piece or job it is about
        self.messages = messages
        self.temperature = temperature
        self.seed = seed
        self.done = done            # called with (task, phone, reply, seconds) when the call ends
        self.order = order
        self.who = "open"           # with no holder: open (any phone) | lead | strongest
        self.holder = None          # the id of the phone that must make this call, if any
        self.exclude = set()        # ids of phones that may not take it
        self.avoid = set()          # models to pass over when there is a choice
        self.piece = None
        self.copy = 0
        self.redo = False           # a redo after a dispute: its result stands
        self.target = None          # the result under check
        self.how = "claim"          # how the phone came by it, for the board
        self.reply = None           # the reply, kept for a restart by the same phone
        self.reply_phone = None
        self.note = {}              # merge: what to write on the board with the reply

    @property
    def does_piece(self):
        return self.kind in ("extract", "answer")


class _Result:
    """What one phone returned for one copy of a piece."""

    def __init__(self, copy, phone, text, final, secs):
        self.copy = copy
        self.phone = phone
        self.text = text        # extract: the finding, or None for NOTHING. answer: the whole text
        self.final = final      # the value to compare: the finding, or the short answer (may be None)
        self.secs = secs
        self.stands = False     # it goes into the merge
        self.wasted = False     # its work was for nothing


class _Piece:
    def __init__(self, pid, kind, chunk=None):
        self.id = pid
        self.kind = kind        # extract | answer
        self.chunk = chunk
        self.need = 0           # how many copies are to be made
        self.open = 0           # copies, checks and redos not yet finished
        self.results = []
        self.takers = set()     # ids of phones that hold, run or have done a copy
        self.redos = 0
        self.voted = False


class _Run:
    def __init__(self, job, c, phones, model, seed, deadline_s, on_entry, should_stop, ask_owner):
        self.job = job
        self.c = c
        self.phones = list(phones)
        self.by_id = dict((p.id, p) for p in self.phones)
        self.model = model
        self.seed = seed
        self.deadline = deadline_s
        self.on_entry = on_entry
        self.should_stop = should_stop
        self.ask_owner = ask_owner

        owned = [p for p in self.phones if p.owner == job.owner]
        self.asker = owned[0] if owned else self.phones[0]
        self.lead = self.asker if c.lead == "asker" else strongest(self.phones)
        # When several phones are free at the same moment, they take open work in this
        # order: the asker's phone first (it is the first to see its own job), then the rest.
        i = self.phones.index(self.asker)
        self.ring = self.phones[i:] + self.phones[:i]
        self.temperature = 0.0 if c.copies == 1 else 0.7

        self.now = 0.0
        self.entries = []
        self.pending = []       # tasks not yet started
        self.running = {}       # phone id -> (task, start, end, cut)
        self.pieces = []
        self.barred = set()     # ids of phones too weak to do a piece under these rules
        self.unsettled = 0
        self.hints = []
        self.seq = 0
        self.merging = False
        self.deadline_hit = False
        self.finished = False
        self.status = None
        self.answer = None
        self.full_answer = ""
        self.work = 0.0
        self.work_by = {}          # phone id -> phone-seconds of model calls
        self.wasted = 0.0
        self.calls = 0
        self.humans = 0

    # --- small helpers ---

    def entry(self, kind, phone, ref, body):
        e = Entry(n=len(self.entries), t=round(self.now, 3), phone=phone, kind=kind, ref=ref,
                  body=body)
        self.entries.append(e)
        if self.on_entry is not None:
            self.on_entry(e)

    def online(self, phone):
        return is_online(phone, self.now)

    def free(self, phone):
        return phone.id not in self.running and self.online(phone)

    def lead_now(self):
        """The phone that leads now: the lead, or the strongest phone online while it is away."""
        if self.online(self.lead):
            return self.lead
        return strongest([p for p in self.phones if self.online(p)])

    def task(self, kind, ref, messages, temperature, seed, done, order):
        self.seq += 1
        t = _Task(self.seq, kind, ref, messages, temperature, seed, done, order)
        self.pending.append(t)
        return t

    def waste(self, result):
        if not result.wasted:
            result.wasted = True
            result.stands = False
            self.wasted += result.secs

    # --- the loop ---

    def run(self):
        try:
            self.begin()
            steps = 0
            while not self.finished:
                steps += 1
                if steps > _MAX_STEPS:
                    raise RuntimeError("the engine did not come to an end")
                if self.should_stop is not None and self.should_stop():
                    self.stop()
                    break
                due = self.deadline is not None and not self.merging
                at_deadline = due and self.now >= self.deadline
                if not at_deadline:
                    self.dispatch()
                t = self.next_end()
                if at_deadline and (t is None or t > self.now):
                    self.hit_deadline()
                    continue
                if not at_deadline:
                    wake = self.next_wake()
                    if wake is not None and (t is None or wake < t):
                        t = wake
                if due and (t is None or t > self.deadline):
                    self.now = float(self.deadline)
                    continue
                if t is None:
                    self.stuck()
                    continue
                self.now = max(self.now, t)
                self.step()
        except _Fail as e:
            self.fail(str(e))
        return Outcome(job_id=self.job.id, answer=self.answer, full_answer=self.full_answer,
                       status=self.status, wait_s=round(self.now, 6), work_s=round(self.work, 6),
                       wasted_s=round(self.wasted, 6), human_questions=self.humans,
                       calls=self.calls, entries=self.entries,
                       work_by=dict((k, round(v, 6)) for k, v in sorted(self.work_by.items())))

    def dispatch(self):
        """Start every waiting task that some phone can take now."""
        self.release_held()
        for task in sorted(self.pending, key=lambda t: (t.order, t.seq)):
            if len(self.running) == len(self.phones):
                break       # every phone is busy
            phone = self.pick_phone(task)
            if phone is not None:
                self.start(task, phone)

    def pick_phone(self, task):
        if task.holder is not None:
            phone = self.by_id[task.holder]
            return phone if self.free(phone) else None
        if task.who == "lead":
            phone = self.lead_now()
            return phone if phone is not None and self.free(phone) else None
        if task.who == "strongest":
            phone = strongest([p for p in self.phones if self.online(p)])
            return phone if phone is not None and self.free(phone) else None
        if task.who == "strongest_other":
            phone = self.strongest_other(task.exclude)
            return phone if phone is not None and self.free(phone) else None
        able = [p for p in self.ring if self.free(p) and p.id not in task.exclude]
        other_model = [p for p in able if p.model not in task.avoid]
        able = other_model or able
        return able[0] if able else None

    def start(self, task, phone):
        if task.reply is None or task.reply_phone != phone.id:
            try:
                reply = self.model.chat(phone.model, task.messages,
                                        max_tokens=MAX_TOKENS[task.kind], seed=task.seed,
                                        temperature=task.temperature)
            except Exception as e:
                raise _Fail("the model call of %s (%s) failed: %s" % (phone.id, phone.model, e))
            self.calls += 1
            task.reply, task.reply_phone = reply, phone.id
        reply = task.reply
        secs = reply.prompt_tokens / float(phone.prefill_tps) \
            + reply.completion_tokens / float(phone.decode_tps)
        end = self.now + secs
        limit = online_until(phone, self.now)
        cut = end > limit
        self.pending.remove(task)
        self.running[phone.id] = (task, self.now, limit if cut else end, cut)
        if task.does_piece:
            task.piece.takers.add(phone.id)
            self.entry("claim", phone.id, task.ref, {"copy": task.copy, "how": task.how})

    def next_end(self):
        ends = [run[2] for run in self.running.values()]
        return min(ends) if ends else None

    def step(self):
        """End the running call that is due first, if one is due now."""
        due = [(run[2], run[0].seq, pid) for pid, run in self.running.items()
               if run[2] <= self.now]
        if not due:
            return
        pid = min(due)[2]
        task, began, end, cut = self.running.pop(pid)
        phone = self.by_id[pid]
        secs = end - began
        self.work += secs
        self.work_by[pid] = self.work_by.get(pid, 0.0) + secs
        if not cut:
            task.done(task, phone, task.reply, secs)
            return
        # The phone went offline in mid call. The task stays with it for now.
        self.wasted += secs
        task.holder = pid
        task.how = "restart"
        self.pending.append(task)
        self.entry("vanish", pid, task.ref, {"what": task.kind, "copy": task.copy,
                                            "after_s": round(secs, 3), "then": self.c.vanish})

    def release_held(self):
        """Under "retake": free the tasks of phones that have been away for the timeout."""
        if self.c.vanish != "retake":
            return
        for task in sorted(self.pending, key=lambda t: t.seq):
            if task.holder is None:
                continue
            phone = self.by_id[task.holder]
            if self.online(phone):
                continue
            if self.now < offline_since(phone, self.now) + self.c.vanish_timeout_s:
                continue
            task.holder = None
            task.how = "retake"
            to = "open"
            if task.does_piece:
                self.let_go(task, phone)
                if self.c.assign != "claim" and not task.redo:
                    other = self.next_in_order(phone, task.piece)
                    if other is not None:
                        task.holder = other.id
                        task.piece.takers.add(other.id)
                        to = other.id
            self.entry("retake", "", task.ref, {"what": task.kind, "copy": task.copy,
                                               "from": phone.id, "to": to})

    def let_go(self, task, phone):
        """The phone no longer holds this task. It stays a taker of the piece only if it
        has done, or still holds, another copy of it."""
        piece = task.piece
        if any(r.phone is phone for r in piece.results):
            return
        if any(t.piece is piece and t.does_piece and t.holder == phone.id for t in self.pending):
            return
        piece.takers.discard(phone.id)

    def next_in_order(self, phone, piece):
        """The phone to re-deal a piece to: the next ones in order, the least loaded first."""
        i = self.phones.index(phone)
        ring = self.phones[i + 1:] + self.phones[:i]
        able = [p for p in ring if self.online(p) and p.id not in piece.takers]
        if not able:
            return None
        load = dict((p.id, 0) for p in able)
        for task in self.pending:
            if task.holder in load:
                load[task.holder] += 1
        return min(able, key=lambda p: load[p.id])   # min keeps the first of equals

    def next_wake(self):
        """The next time a waiting task may be able to start because a phone returns
        (or because its holder has been away for the timeout). None if there is none."""
        best = None
        for task in self.pending:
            times = []
            if task.holder is not None:
                phone = self.by_id[task.holder]
                if not self.online(phone):
                    times.append(next_online(phone, self.now))
                    if self.c.vanish == "retake":
                        times.append(offline_since(phone, self.now) + self.c.vanish_timeout_s)
            else:
                for phone in self.phones:
                    if self.online(phone):
                        continue
                    if task.who == "open" and phone.id in task.exclude:
                        continue
                    times.append(next_online(phone, self.now))
            for t in times:
                if t is not None and t > self.now and (best is None or t < best):
                    best = t
        return best

    def stuck(self):
        """Nothing runs and nothing can ever start. Give up what can be given up, or fail."""
        alive = [p for p in self.phones if next_online(p, self.now) is not None]
        if not alive:
            raise _Fail("no phone is online and none returns")
        if not self.pending:
            raise _Fail("the engine has nothing left to do")
        for task in sorted(self.pending, key=lambda t: t.seq):
            if task.holder is not None:
                raise _Fail("%s waits for phone %s, which never returns" % (task.ref, task.holder))
            if task.who != "open":
                raise _Fail("no phone can do the %s" % task.kind)
            self.pending.remove(task)
            self.give_up(task)

    def give_up(self, task):
        """No phone will ever be able to take this open task."""
        piece = task.piece
        why = "no other phone"
        if task.kind == "check":
            result = task.target
            result.stands = True
            self.entry("check", "", piece.id, {"how": "peer", "copy": result.copy,
                                               "of": result.phone.id, "verdict": "skipped",
                                               "why": why})
        elif task.redo:
            self.entry("dispute", "", piece.id, {"how": "drop", "why": why})
        else:
            piece.need -= 1
            self.entry("piece", "", piece.id, {"copies": piece.need, "why": why})
            self.maybe_vote(piece)
        self.close(piece)

    # --- ways to end ---

    def drop_running(self):
        """Count the calls that are cut short by the end of the job."""
        for pid, (task, began, end, cut) in self.running.items():
            self.work += self.now - began
            self.work_by[pid] = self.work_by.get(pid, 0.0) + (self.now - began)
            self.wasted += self.now - began
        self.running.clear()
        self.pending[:] = []

    def stop(self):
        self.drop_running()
        self.entry("stop", "", self.job.id, {"why": "stopped"})
        self.finish(None, "", "stopped")

    def fail(self, error):
        self.drop_running()
        self.finish(None, "", "failed", error)

    def hit_deadline(self):
        dropped = len(self.running) + len(self.pending)
        self.drop_running()
        self.deadline_hit = True
        self.entry("stop", "", self.job.id, {"why": "deadline", "dropped": dropped})
        self.begin_merge()

    def finish(self, answer, full_answer, status=None, error=None):
        if status is None:
            status = "deadline" if self.deadline_hit else "done"
        self.answer, self.full_answer, self.status = answer, full_answer, status
        body = {"answer": answer, "status": status}
        if error is not None:
            body["error"] = error
        self.entry("answer", "", self.job.id, body)
        self.finished = True

    # --- the job ---

    def begin(self):
        job = self.job
        self.entry("job", self.asker.id, job.id, {
            "kind": job.kind, "owner": job.owner, "question": _short(job.question),
            "docs": len(job.docs), "constitution": self.c.name,
            "phones": [p.id for p in self.phones], "lead": self.lead.id})
        if job.kind == "opinion":
            piece = _Piece("answer", "answer")
            self.add_pieces([piece])
        elif self.c.split == "phone":
            t = self.task("plan", job.id, prompts.plan(job.question), 0.0,
                          call_seed(self.seed, "plan", 0, 0), self.plan_done, LEAD_FIRST)
            t.who = "lead"
        else:
            self.split("")

    def plan_done(self, task, phone, reply, secs):
        lines = [re.sub(r"^\s*(?:[-*]+|\d+[.)])\s*", "", line).strip()
                 for line in str(reply.text).splitlines()]
        self.hints = [_short(line, 80) for line in lines if line][:3]
        self.split(phone.id)

    def split(self, by):
        cut = cut_chunks(self.job.docs, self.c.chunk_words)
        body = {"how": self.c.split, "pieces": len(cut)}
        if self.c.split == "phone":
            body["hints"] = self.hints
        self.entry("split", by, self.job.id, body)
        self.add_pieces([_Piece(ch.id, "extract", ch) for ch in cut])

    def copy_task(self, piece, copy, attempt, order):
        if piece.kind == "extract":
            messages = prompts.extract(self.job.question, piece.chunk.title, piece.chunk.text,
                                       self.hints)
        else:
            messages = prompts.answer(self.job.question)
        t = self.task(piece.kind, piece.id, messages, self.temperature,
                      call_seed(self.seed, piece.id, copy, attempt), self.copy_done, order)
        t.piece, t.copy = piece, copy
        t.exclude = piece.takers        # the same set, so it follows the piece
        return t

    def add_pieces(self, pieces):
        """Put the pieces on the board, make their copies, and deal them if the rules say so."""
        self.pieces = pieces
        self.unsettled = len(pieces)
        if not pieces:
            self.begin_merge()
            return
        dealing = self.c.assign != "claim"
        # Who may do a piece: phones of the least strength the rules ask for; if there is
        # none such, every phone (a phone alone always reads for itself).
        able_ids = set(p.id for p in self.phones if p.strength >= self.c.readers
                       and (not self.c.readers_max or p.strength <= self.c.readers_max))
        if not able_ids:    # nobody in the range: the phones strong enough, whatever the upper limit
            able_ids = set(p.id for p in self.phones if p.strength >= self.c.readers)
        if not able_ids:
            able_ids = set(p.id for p in self.phones)
        self.barred = set(p.id for p in self.phones if p.id not in able_ids)
        pool = [p for p in self.phones if p.id in able_ids]
        if dealing:
            pool = [p for p in pool if self.online(p)] \
                or [p for p in pool if next_online(p, self.now) is not None] \
                or pool
        copies = max(1, min(self.c.copies, len(pool)))
        dealt = dict((p.id, 0) for p in pool)
        turn = 0
        slots = []
        if self.c.assign == "lot":
            # By lot: every able phone gets the same number of slots, and the slots are shuffled.
            share = -(-copies * len(pieces) // len(pool))
            slots = [p for p in pool for _ in range(share)]
            random.Random(call_seed(self.seed, "lot", 0, 0)).shuffle(slots)
        for piece in pieces:
            piece.need = piece.open = copies
            piece.takers.update(self.barred)    # they may never take a copy of it
            to = []
            for copy in range(copies):
                task = self.copy_task(piece, copy, 0, COPY_LAST)
                if not dealing:
                    continue
                able = [p for p in pool[turn:] + pool[:turn] if p.id not in piece.takers]
                if self.c.assign == "deal":
                    phone = able[0]
                    turn = (pool.index(phone) + 1) % len(pool)
                elif self.c.assign == "lot":
                    drawn = [p for p in slots if p.id not in piece.takers]
                    phone = drawn[0] if drawn else min(able, key=lambda p: dealt[p.id])
                    if drawn:
                        slots.remove(phone)
                else:
                    # In proportion to speed: the phone whose share is the least filled.
                    able = [p for p in pool if p.id not in piece.takers]
                    phone = min(able, key=lambda p: (dealt[p.id] + 1) / float(p.decode_tps))
                dealt[phone.id] += 1
                piece.takers.add(phone.id)
                task.holder = phone.id
                task.how = "deal"
                to.append(phone.id)
            body = {"copies": copies}
            if piece.chunk is not None:
                body["title"] = piece.chunk.title
                body["words"] = len(piece.chunk.text.split())
            if dealing:
                body["to"] = to
            self.entry("piece", "", piece.id, body)
        if dealing:
            self.prefetch([t for t in self.pending if t.holder is not None and t.reply is None])

    def prefetch(self, tasks):
        """Dealt work is known in advance. A model that takes many calls at once (real phones,
        each working through its own calls) gets them all now, so the phones work side by side
        in real time as they do on the simulated clock. Other models are called one at a time,
        when a task starts, as before."""
        many = getattr(self.model, "chat_many", None)
        if many is None or len(tasks) < 2:
            return
        calls = [(self.by_id[t.holder].model, t.messages, MAX_TOKENS[t.kind], t.seed, t.temperature)
                 for t in tasks]
        try:
            replies = many(calls)
        except Exception as e:
            raise _Fail("the model calls of the dealt pieces failed: %s" % (e,))
        for t, reply in zip(tasks, replies):
            if reply is not None:
                t.reply, t.reply_phone = reply, t.holder
                self.calls += 1

    def copy_done(self, task, phone, reply, secs):
        piece = task.piece
        if piece.kind == "extract":
            text = prompts.parse_extract(reply.text)
            if text is not None:
                text = _short(text)
            result = _Result(task.copy, phone, text, text, secs)
            body = {"copy": task.copy, "found": text is not None, "text": text or ""}
        else:
            final = prompts.final_answer(reply.text)
            result = _Result(task.copy, phone, str(reply.text), final, secs)
            body = {"copy": task.copy, "answer": final, "text": _short(reply.text)}
        if task.redo:
            body["redo"] = True
        piece.results.append(result)
        self.entry("result", phone.id, piece.id, body)
        usable = result.text is not None
        if task.redo or self.c.check == "none":
            result.stands = usable
        elif self.c.check == "peer":
            if usable and len(self.phones) > 1:
                self.add_check(piece, result)
                return      # the copy stays open until its check ends
            result.stands = usable
            if usable:
                self.entry("check", "", piece.id, {"how": "peer", "copy": result.copy,
                                                   "of": phone.id, "verdict": "skipped",
                                                   "why": "no other phone"})
        else:
            self.maybe_vote(piece)
        self.close(piece)

    def close(self, piece):
        """One copy, check or redo of the piece has finished."""
        piece.open -= 1
        if piece.open > 0 or self.merging:
            return
        self.unsettled -= 1
        if self.unsettled == 0:
            self.begin_merge()

    # --- checks ---

    def add_check(self, piece, result):
        if piece.kind == "extract":
            messages = prompts.check_finding(self.job.question, piece.chunk.text, result.text)
        else:
            messages = prompts.check_answer(self.job.question, result.text)
        t = self.task("check", piece.id, messages, 0.0,
                      call_seed(self.seed, piece.id + "/check", result.copy, piece.redos),
                      self.check_done, CHECK_NEXT)
        t.piece, t.copy, t.target = piece, result.copy, result
        t.exclude = set([result.phone.id])
        if self.c.checkers == "not_weaker":
            t.exclude.update(p.id for p in self.phones if p.strength < result.phone.strength)
        t.avoid = set([result.phone.model])

    def check_done(self, task, phone, reply, secs):
        piece, result = task.piece, task.target
        ok = prompts.parse_verdict(reply.text)
        self.entry("check", phone.id, piece.id, {
            "how": "peer", "copy": result.copy, "of": result.phone.id,
            "verdict": "supported" if ok else "unsupported"})
        if ok:
            result.stands = True
        else:
            self.dispute(piece, [result], "the check failed")
        self.close(piece)

    def maybe_vote(self, piece):
        """Majority check: once all the copies are in, count them."""
        if self.c.check != "majority" or piece.voted or len(piece.results) < piece.need:
            return
        piece.voted = True
        results = list(piece.results)
        if not results:
            return
        if piece.kind == "extract":
            groups = [[r for r in results if r.text is not None],
                      [r for r in results if r.text is None]]
        else:
            groups = []
            for r in results:
                for group in groups:
                    if same_answer(r.final, group[0].final):
                        group.append(r)
                        break
                else:
                    groups.append([r])
        top = max(groups, key=len)      # max keeps the first of equals
        body = {"how": "majority", "copies": len(results), "agree": len(top)}
        if 2 * len(top) <= len(results):
            body["verdict"] = "split"
            self.entry("check", "", piece.id, body)
            self.dispute(piece, results, "the copies do not agree")
            return
        for r in results:
            if r not in top:
                self.waste(r)
        if piece.kind == "answer":
            for r in top:
                r.stands = True
            body["verdict"] = "accepted"
            body["answer"] = top[0].final
        elif top[0].text is not None:
            best = strongest([r.phone for r in top])
            for r in top:
                r.stands = r.phone is best
            body["verdict"] = "accepted"
            body["of"] = best.id
        else:
            body["verdict"] = "rejected"
        self.entry("check", "", piece.id, body)

    # --- disputes ---

    def dispute(self, piece, disputed, why):
        how = self.c.dispute
        body = {"how": how, "why": why, "copies": [r.copy for r in disputed]}
        if how == "drop":
            for r in disputed:
                self.waste(r)
            self.entry("dispute", "", piece.id, body)
        elif how == "redo":
            for r in disputed:
                self.waste(r)
            can = piece.redos < self.c.redo_max and \
                any(p.id not in piece.takers for p in self.phones)
            body["then"] = "redo" if can else "dropped, no redo is left"
            self.entry("dispute", "", piece.id, body)
            if can:
                self.add_redo(piece, disputed, "open")
        elif how == "strongest":
            judge = strongest([p for p in self.phones if self.online(p)])
            mine = [r for r in piece.results if r.phone is judge and not r.wasted]
            if mine:
                # The strongest phone online has already done this piece: its result stands.
                keep = mine[-1]
                for r in disputed:
                    if r is not keep:
                        self.waste(r)
                keep.stands = keep.text is not None
                body["then"] = "the result of %s stands" % judge.id
                self.entry("dispute", "", piece.id, body)
            else:
                for r in disputed:
                    self.waste(r)
                body["then"] = "redo"
                self.entry("dispute", "", piece.id, body)
                self.add_redo(piece, disputed, "strongest")
        else:
            body["then"] = "the owner is asked" if self.ask_owner is not None \
                else "dropped, there is nobody to ask"
            self.entry("dispute", "", piece.id, body)
            self.ask(piece, disputed)

    def add_redo(self, piece, disputed, who):
        piece.redos += 1
        piece.open += 1
        t = self.copy_task(piece, disputed[0].copy, piece.redos, CHECK_NEXT)
        t.redo = True
        t.who = who
        t.how = "redo" if who == "open" else "strongest"
        t.avoid = set(r.phone.model for r in disputed)

    def ask(self, piece, disputed):
        """Put a dispute to the owner of the job. The chosen option stands."""
        options = []
        for r in disputed:
            if r.final is None:
                continue
            if piece.kind == "extract":
                known = r.final in options
            else:
                known = any(same_answer(r.final, o) for o in options)
            if not known:
                options.append(r.final)
        if self.ask_owner is None or not options:
            for r in disputed:
                self.waste(r)
            return
        options.append("NOTHING")
        if piece.kind == "extract":
            question = 'The phones do not agree on a passage of "%s". Which is right? ' \
                       '(NOTHING: it says nothing about the question.)' % piece.chunk.title
        else:
            question = "The phones do not agree on the answer. Which is right? " \
                       "(NOTHING: none of them.)"
        chosen = self.ask_owner({"job": self.job.id, "piece": piece.id, "question": question,
                                 "options": list(options)})
        self.humans += 1
        self.entry("human", "", piece.id, {"owner": self.job.owner, "question": question,
                                          "options": options, "chosen": chosen})
        if chosen is None or chosen not in options:
            for r in disputed:
                self.waste(r)
            return
        if chosen == "NOTHING":
            # The copies that said NOTHING were right; the others were not.
            for r in disputed:
                if r.final is not None:
                    self.waste(r)
            return
        if piece.kind == "extract":
            right = [r for r in disputed if r.final == chosen]
            best = strongest([r.phone for r in right])
            for r in right:
                r.stands = r.phone is best
        else:
            right = [r for r in disputed if same_answer(r.final, chosen)]
            for r in right:
                r.stands = True
        for r in disputed:
            if r not in right:
                self.waste(r)

    # --- the final answer ---

    def begin_merge(self):
        self.merging = True
        if self.job.kind == "read":
            self.merge_read()
        else:
            self.merge_opinion()

    def merge_task(self, messages):
        t = self.task("merge", self.job.id, messages, 0.0, call_seed(self.seed, "merge", 0, 0),
                      self.merge_done, LEAD_FIRST)
        t.who = "lead"
        return t

    def merge_read(self):
        findings = []
        for piece in self.pieces:
            for r in piece.results:
                pair = (piece.chunk.title, r.text)
                if r.stands and pair not in findings:
                    findings.append(pair)
        if not findings:
            self.entry("merge", "", self.job.id, {"findings": 0})
            self.finish("NOT FOUND", "ANSWER: NOT FOUND")
            return
        t = self.merge_task(prompts.merge_read(self.job.question, findings[:MAX_FINDINGS]))
        t.note = {"findings": len(findings)}
        if len(findings) > MAX_FINDINGS:
            t.note["left_out"] = len(findings) - MAX_FINDINGS

    def merge_opinion(self):
        standing = [r for piece in self.pieces for r in piece.results if r.stands]
        if not standing:
            self.entry("merge", "", self.job.id, {"answers": 0})
            self.finish(None, "")
            return
        if self.c.merge == "majority":
            # The most common answer; among equals, the one held by the strongest phone.
            groups = []
            for r in standing:
                for group in groups:
                    if same_answer(r.final, group[0].final):
                        group.append(r)
                        break
                else:
                    groups.append([r])

            def rank(group):
                best = strongest([r.phone for r in group])
                return (-len(group), -best.strength, best.id)

            top = min(groups, key=rank)
            best = strongest([r.phone for r in top])
            winner = [r for r in top if r.phone is best][0]
            self.entry("merge", "", self.job.id, {"how": "majority", "answers": len(standing),
                                                 "agree": len(top), "of": best.id})
            self.finish(winner.final, winner.text)
            return
        if len(standing) == 1:
            only = standing[0]
            self.entry("merge", "", self.job.id, {"how": "single", "answers": 1,
                                                 "of": only.phone.id})
            self.finish(only.final, only.text)
            return
        t = self.merge_task(prompts.merge_opinion(self.job.question, [r.text for r in standing]))
        t.note = {"how": "lead", "answers": len(standing)}

    def strongest_other(self, exclude):
        """The strongest phone online that is not in exclude: among the phones that may read if
        there is one, else among all."""
        others = [p for p in self.phones if self.online(p) and p.id not in exclude]
        able = [p for p in others if p.strength >= self.c.readers]
        return strongest(able or others)

    def merge_done(self, task, phone, reply, secs):
        body = dict(task.note)
        body["text"] = _short(reply.text, 600)
        mine = (phone, prompts.final_answer(reply.text), str(reply.text))
        merges = getattr(self, "merges", None)
        check = self.c.merge_check == "second" and self.job.kind == "read"
        if not check:
            self.entry("merge", phone.id, self.job.id, body)
            self.finish(mine[1], mine[2])
            return
        if merges is None:
            merges = self.merges = []
        merges.append(mine)
        body["copy"] = len(merges)
        taken = set(m[0].id for m in merges)
        if len(merges) == 1:
            if self.strongest_other(taken) is None:      # nobody else to write a second answer
                self.entry("merge", phone.id, self.job.id, body)
                self.finish(mine[1], mine[2])
                return
            self.entry("merge", phone.id, self.job.id, body)
            self.another_merge(task, taken, 1)
            return
        first = merges[0]
        if len(merges) == 2:
            if same_answer(first[1], mine[1]):
                body["verdict"] = "the two answers agree"
                self.entry("merge", phone.id, self.job.id, body)
                self.finish(first[1], first[2])
                return
            if self.strongest_other(taken) is None:
                body["verdict"] = "the two answers differ and there is no third phone: the lead's stands"
                self.entry("merge", phone.id, self.job.id, body)
                self.finish(first[1], first[2])
                return
            body["verdict"] = "the two answers differ: a third phone writes one"
            self.entry("merge", phone.id, self.job.id, body)
            self.another_merge(task, taken, 2)
            return
        second = merges[1]
        if same_answer(first[1], mine[1]):
            body["verdict"] = "agrees with the first"
            keep = first
        elif same_answer(second[1], mine[1]):
            body["verdict"] = "agrees with the second"
            keep = second
        else:
            body["verdict"] = "no two agree: the lead's stands"
            keep = first
        self.entry("merge", phone.id, self.job.id, body)
        self.finish(keep[1], keep[2])

    def another_merge(self, task, taken, copy):
        t = self.task("merge", self.job.id, task.messages, 0.0, call_seed(self.seed, "merge", copy, 0),
                      self.merge_done, LEAD_FIRST)
        t.who = "strongest_other"
        t.exclude = set(taken)
        t.note = dict(task.note)


def run_job(job, constitution, phones, model, *, seed=0, deadline_s=None,
            on_entry=None, should_stop=None, ask_owner=None):
    """Run one job under a work constitution and return its Outcome. See types.py."""
    validate(constitution)
    if not phones:
        raise ValueError("run_job needs at least one phone")
    if len(set(p.id for p in phones)) != len(phones):
        raise ValueError("two phones have the same id")
    if job.kind not in ("read", "opinion"):
        raise ValueError("unknown job kind %r (use read or opinion)" % (job.kind,))
    run = _Run(job, constitution, phones, model, seed, deadline_s, on_entry, should_stop,
               ask_owner)
    return run.run()
