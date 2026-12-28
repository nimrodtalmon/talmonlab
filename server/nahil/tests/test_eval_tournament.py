"""Tests of the tournament and the amendment search, with a stub engine and a stub model.

Run from the project folder:  python -m unittest discover -s tests -p "test_eval*.py"
"""
import contextlib
import dataclasses
import io
import json
import os
import sys
import tempfile
import types as pytypes
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import nahil                                              # noqa: E402
from nahil import evalset, tournament                     # noqa: E402
from nahil.types import Constitution, Job, Outcome, Phone  # noqa: E402


def make_tasks(n=6):
    tasks = []
    for i in range(n):
        kind = "read" if i % 2 == 0 else "opinion"
        job = Job(id="t%d" % i, owner="", kind=kind, question="What is %d plus ten?" % i)
        tasks.append(evalset.Task(id=job.id, job=job, gold=str(10 + i), accept=[], kind=kind,
                                  note="stub", sub="needle" if kind == "read" else "arithmetic"))
    return tasks


def make_phones():
    return [Phone(id="p1", owner="ada", model="small", decode_tps=20, prefill_tps=150, strength=1),
            Phone(id="p2", owner="ben", model="mid", decode_tps=30, prefill_tps=250, strength=2),
            Phone(id="p3", owner="cy", model="big", decode_tps=12, prefill_tps=100, strength=3)]


class StubModel:
    hits = 7

    def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
        raise AssertionError("the stub engine does not call the model")


class StubEngine:
    """A run_job with fixed behaviour per constitution name.

    good   always right, waits 50.
    bad    always wrong, waits 30, asks the owner once.
    slow   right on odd tasks only, waits 150.
    alone  right on even tasks, needs 100; with a shorter deadline it answers nothing.
    """

    def __init__(self):
        self.calls = []

    def __call__(self, job, constitution, phones, model, *, seed=0, deadline_s=None,
                 on_entry=None, should_stop=None, ask_owner=None):
        index = int(job.id[1:])
        gold = str(10 + index)
        self.calls.append({"job": job.id, "owner": job.owner, "name": constitution.name,
                           "phones": [p.id for p in phones], "seed": seed,
                           "deadline_s": deadline_s})
        name = constitution.name
        status, human = "done", 0
        if name == "alone":
            wait, work, wasted, calls = 100.0, 100.0, 0.0, 3
            answer = gold if index % 2 == 0 else "999"
            if deadline_s is not None and deadline_s < wait:
                status, answer, wait, work = "deadline", None, deadline_s, deadline_s
        elif name == "good":
            wait, work, wasted, calls, answer = 50.0, 200.0, 20.0, 8, "The total is %s." % gold
        elif name == "bad":
            wait, work, wasted, calls = 30.0, 100.0, 50.0, 4
            picked = ask_owner({"job": job.id, "piece": "x", "question": "which?",
                                "options": ["It is 999", "It is %s" % gold, "NOTHING"]})
            human = 1
            # The oracle points at the right option; this bad swarm ignores it.
            assert picked == "It is %s" % gold
            answer = "999"
        elif name == "slow":
            wait, work, wasted, calls = 150.0, 300.0, 0.0, 9
            answer = gold if index % 2 == 1 else None
        else:
            raise AssertionError(name)
        return Outcome(job_id=job.id, answer=answer, full_answer=answer or "", status=status,
                       wait_s=wait, work_s=work, wasted_s=wasted, human_questions=human,
                       calls=calls, entries=[])


def rows_by_name(results):
    return {r["name"]: r for r in results["rows"]}


class TestOracle(unittest.TestCase):
    def test_picks_the_option_with_the_gold(self):
        task = make_tasks(1)[0]                            # gold "10"
        oracle = tournament.make_oracle(task)
        options = ["The budget was 1,010", "It came to 10 crowns", "10", "NOTHING"]
        self.assertEqual(oracle({"options": options}), "It came to 10 crowns")
        self.assertIsNone(oracle({"options": ["11", "NOTHING"]}))
        self.assertIsNone(oracle({"options": []}))
        self.assertIsNone(oracle({}))

    def test_text_gold(self):
        job = Job(id="x", owner="", kind="read", question="Who?")
        task = evalset.Task(id="x", job=job, gold="Dalia Kelorin", accept=["dalia kelorin"],
                            kind="read", note="")
        oracle = tournament.make_oracle(task)
        options = ["Tomas Branavel was elected chair", "Dalia Kelorin was elected treasurer"]
        self.assertEqual(oracle({"options": options}), options[1])

    def test_partial_facts_of_generated_tasks(self):
        """For a question that needs two facts, the owner recognises each of them."""
        seen = 0
        for task in evalset.generate_read(30, 7):
            oracle = tournament.make_oracle(task)
            used = [e for e in task.meta["ledger"]
                    if e["doc"] in task.meta["used_docs"] and e["type"] != "header"]
            other = [e["text"] for e in task.meta["ledger"]
                     if e["doc"] not in task.meta["used_docs"] and e["type"] == "header"]
            if task.sub == "absent":
                self.assertEqual(task.meta["support"], [])
                near = task.note.split(": ", 2)[-1]
                self.assertEqual(oracle({"options": [near, "NOTHING"]}), "NOTHING")
                continue
            if task.sub == "needle":
                # The fact itself is chosen; a passage that only shares a number is not.
                fact = [e for e in used if e["key"] == task.meta["args"]["ref"]["key"]
                        and e["attr"] == task.meta["args"]["ref"]["attr"]][0]
                self.assertEqual(oracle({"options": [other[0], fact["text"], "NOTHING"]}),
                                 fact["text"], task.id)
                if task.gold.isdigit() and int(task.gold) < 100:
                    self.assertIsNone(oracle({"options": ["Somebody counted %s of them." % task.gold]}))
                continue
            if task.meta["compute"] not in ("sum", "diff"):
                continue
            seen += 1
            for ref in task.meta["args"]["refs"]:
                fact = [e for e in used if e["key"] == ref["key"] and e["attr"] == ref["attr"]
                        and e["type"] == ref["type"]][0]
                options = [other[0], fact["text"], "NOTHING"]
                self.assertEqual(oracle({"options": options}), fact["text"], task.id)
            self.assertIsNone(oracle({"options": [other[0], "NOTHING"]}))
        self.assertGreater(seen, 3)

    def test_a_small_number_needs_its_key_word(self):
        job = Job(id="x", owner="", kind="read", question="How many more?")
        task = evalset.Task(id="x", job=job, gold="5", accept=[], kind="read", note="",
                            meta={"support": [
                                ["27", "- Choir folders: 27, kept in the music cupboard", "choir folders", "2019"],
                                ["32", "- 32 choir folders in the music cupboard", "choir folders", "2020"],
                                ["47", "47 members were present.", "agm", "2020"],
                                ["1650", "The 2022 spring concert raised 1,650 euros.", "spring concert", "2022"]]})
        oracle = tournament.make_oracle(task)
        self.assertIsNone(oracle({"options": ["Hymn books: 27, kept in the cupboard"]}))
        self.assertEqual(oracle({"options": ["Hymn books: 27", "27 choir folders in the cupboard"]}),
                         "27 choir folders in the cupboard")
        self.assertEqual(oracle({"options": ["It raised 1,650 euros."]}), "It raised 1,650 euros.")
        self.assertEqual(oracle({"options": ["47 lab members were present"]}), "47 lab members were present")
        self.assertIsNone(oracle({"options": ["47 tambourines"]}))
        # The answer (5) is worked out; a passage that happens to hold a 5 is not chosen.
        self.assertEqual(oracle({"options": ["5 hymn books", "Choir folders: 32"]}),
                         "Choir folders: 32")
        self.assertIsNone(oracle({"options": ["5 hymn books", "NOTHING"]}))

    def test_not_found_gold(self):
        job = Job(id="x", owner="", kind="read", question="Who?")
        task = evalset.Task(id="x", job=job, gold="NOT FOUND", accept=[], kind="read", note="")
        oracle = tournament.make_oracle(task)
        self.assertEqual(oracle({"options": ["Dalia Kelorin", "NOTHING"]}), "NOTHING")
        self.assertIsNone(oracle({"options": ["Dalia Kelorin", "Tomas Branavel"]}))


class TestRun(unittest.TestCase):
    def setUp(self):
        self.tasks = make_tasks()
        self.phones = make_phones()
        self.cons = [Constitution(name="good"), Constitution(name="bad", copies=2),
                     Constitution(name="slow", check="peer")]
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "results.json")

    def run_all(self, engine=None, **kw):
        engine = engine or StubEngine()
        results = tournament.run(self.cons, self.tasks, self.phones, StubModel(), engine,
                                 seed=5, **kw)
        return results, engine

    def test_rows(self):
        results, engine = self.run_all()
        json.dumps(results)                                # JSON-serialisable
        rows = rows_by_name(results)
        self.assertEqual([r["name"] for r in results["rows"]],
                         ["good", "bad", "slow", "alone", "alone@good", "alone@bad", "alone@slow"])
        good = rows["good"]
        self.assertEqual((good["n"], good["correct"], good["accuracy"]), (6, 6, 1.0))
        self.assertEqual(good["type"], "constitution")
        self.assertAlmostEqual(good["wilson_low"], 0.6097, places=3)
        self.assertEqual(good["wilson_high"], 1.0)
        self.assertEqual(good["mean_wait_s"], 50.0)
        self.assertEqual(good["mean_work_s"], 200.0)
        self.assertAlmostEqual(good["wasted_fraction"], 0.1)
        self.assertEqual(good["human_per_job"], 0.0)
        self.assertEqual(good["calls_per_job"], 8.0)
        self.assertEqual(good["by_kind"], {"opinion": {"n": 3, "correct": 3, "accuracy": 1.0},
                                           "read": {"n": 3, "correct": 3, "accuracy": 1.0}})
        self.assertEqual(sorted(good["by_sub"]), ["arithmetic", "needle"])
        self.assertEqual(good["statuses"], {"done": 6})
        bad = rows["bad"]
        self.assertEqual((bad["correct"], bad["accuracy"]), (0, 0.0))
        self.assertAlmostEqual(bad["wasted_fraction"], 0.5)
        self.assertEqual(bad["human_per_job"], 1.0)
        alone = rows["alone"]
        self.assertEqual(alone["type"], "baseline")
        self.assertEqual((alone["n"], alone["correct"]), (6, 3))
        self.assertNotIn("gain", alone)
        self.assertEqual(rows["alone@good"]["statuses"], {"deadline": 6})
        self.assertEqual(rows["alone@good"]["correct"], 0)
        self.assertEqual(rows["alone@good"]["mean_wait_s"], 50.0)

    def test_gains_and_paired_counts(self):
        results, _ = self.run_all()
        rows = rows_by_name(results)
        # good: the lone phone has no answer after 50 s, the swarm is always right.
        self.assertEqual(rows["good"]["gain"], 1.0)
        self.assertEqual(rows["good"]["paired"]["swarm_only"], 6)
        self.assertEqual(rows["good"]["paired"]["alone_only"], 0)
        self.assertEqual((rows["good"]["swarm_only"], rows["good"]["alone_only"]), (6, 0))
        # bad: both always wrong.
        self.assertEqual(rows["bad"]["gain"], 0.0)
        self.assertEqual(rows["bad"]["paired"]["neither"], 6)
        # slow: the swarm is right on odd tasks, the lone phone (in time) on even ones.
        slow = rows["slow"]
        self.assertEqual(slow["gain"], 0.0)
        self.assertEqual((slow["paired"]["swarm_only"], slow["paired"]["alone_only"]), (3, 3))
        self.assertEqual(slow["paired"]["n"], 6)
        self.assertEqual(rows["alone@slow"]["accuracy"], 0.5)
        # Odd tasks are "opinion" here, so slow gains there and loses on "read".
        self.assertEqual(slow["gain_by_kind"], {"opinion": 1.0, "read": -1.0})
        self.assertEqual(slow["gain_by_sub"], {"arithmetic": 1.0, "needle": -1.0})
        self.assertEqual(rows["good"]["gain_by_kind"], {"opinion": 1.0, "read": 1.0})

    def test_baseline_calls(self):
        results, engine = self.run_all()
        alone_calls = [c for c in engine.calls if c["name"] == "alone"]
        # One free run per task, and one with a deadline for good and for bad; the lone
        # phone needs 100 s, so for slow (150 s) the free run is reused, not run again.
        self.assertEqual(len([c for c in alone_calls if c["deadline_s"] is None]), 6)
        self.assertEqual(sorted(c["deadline_s"] for c in alone_calls if c["deadline_s"] is not None),
                         [30.0] * 6 + [50.0] * 6)
        reused = [r for r in results["tasks"] if r["row"] == "alone@slow"]
        self.assertTrue(all(r["reused"] and r["deadline_s"] == 150.0 for r in reused))
        for c in engine.calls:
            if c["name"] == "alone":
                owner_phone = [p.id for p in self.phones if p.owner == c["owner"]]
                self.assertEqual(c["phones"], owner_phone)
            else:
                self.assertEqual(c["phones"], ["p1", "p2", "p3"])

    def test_owner_rotation_and_seeds(self):
        results, engine = self.run_all()
        want = {"t0": "ada", "t1": "ben", "t2": "cy", "t3": "ada", "t4": "ben", "t5": "cy"}
        for c in engine.calls:
            self.assertEqual(c["owner"], want[c["job"]])
        for r in results["tasks"]:
            self.assertEqual(r["owner"], want[r["task"]])
            self.assertEqual(r["owner_class"], {"ada": 1, "ben": 2, "cy": 3}[r["owner"]])
        # A task gets the same seed under every constitution, and tasks get different seeds.
        seeds = {}
        for c in engine.calls:
            seeds.setdefault(c["job"], set()).add(c["seed"])
        self.assertTrue(all(len(s) == 1 for s in seeds.values()))
        self.assertEqual(len({min(s) for s in seeds.values()}), 6)
        # The tasks themselves are left untouched.
        self.assertTrue(all(t.job.owner == "" for t in self.tasks))
        self.assertEqual(results["meta"]["members"], ["ada", "ben", "cy"])

    def test_by_owner_class(self):
        results, _ = self.run_all()
        by = results["by_owner_class"]
        self.assertEqual(sorted(by), ["bad", "good", "slow"])
        self.assertEqual(sorted(by["good"]), ["1", "2", "3"])
        self.assertEqual(by["good"]["1"]["n"], 2)
        self.assertEqual(by["good"]["1"]["gain"], 1.0)
        # ada asks t0 and t3: slow is right on t3 only, the lone phone on t0 only.
        self.assertEqual(by["slow"]["1"]["accuracy"], 0.5)
        self.assertEqual(by["slow"]["1"]["alone_accuracy"], 0.5)
        self.assertEqual(by["slow"]["1"]["gain"], 0.0)
        # ben asks t1 and t4; cy asks t2 and t5.
        self.assertEqual(by["slow"]["2"]["accuracy"], 0.5)
        self.assertEqual((by["slow"]["3"]["swarm_only"], by["slow"]["3"]["alone_only"]), (1, 1))

    def test_meta_and_tasks(self):
        results, _ = self.run_all()
        meta = results["meta"]
        self.assertEqual(meta["seed"], 5)
        self.assertEqual(meta["tasks_by_kind"], {"read": 3, "opinion": 3})
        self.assertEqual(meta["task_ids"], ["t%d" % i for i in range(6)])
        self.assertEqual(len(meta["phones"]), 3)
        self.assertEqual(meta["cache_hits"], 7)
        self.assertTrue(meta["started"] and meta["finished"])
        self.assertFalse(meta["stopped"])
        self.assertEqual(sorted(meta["constitutions"]), ["bad", "good", "slow"])
        self.assertEqual(meta["constitutions"]["bad"]["copies"], 2)
        self.assertEqual(len(results["tasks"]), 6 * 7)
        record = [r for r in results["tasks"] if r["row"] == "good" and r["task"] == "t4"][0]
        self.assertEqual(record["answer"], "The total is 14.")
        self.assertEqual(record["gold"], "14")
        self.assertTrue(record["correct"])
        for key in ("status", "wait_s", "work_s", "wasted_s", "human_questions", "calls", "kind", "sub"):
            self.assertIn(key, record)

    def test_no_baselines(self):
        results, engine = self.run_all(baselines=False)
        self.assertEqual([r["name"] for r in results["rows"]], ["good", "bad", "slow"])
        self.assertIsNone(results["rows"][0]["gain"])
        self.assertEqual(len(engine.calls), 18)
        self.assertEqual(results["by_owner_class"]["good"]["1"]["accuracy"], 1.0)
        self.assertIsNone(results["by_owner_class"]["good"]["1"]["gain"])

    def test_alone_constitution_is_passed_in(self):
        seen = []

        def engine(job, constitution, phones, model, **kw):
            seen.append(constitution)
            return Outcome(job.id, "1", "1", "done", 1.0, 1.0, 0.0, 0, 1, [])

        mine = Constitution(name="alone", chunk_words=123)
        tournament.run([Constitution(name="x")], self.tasks[:1], self.phones, StubModel(),
                       engine, alone=mine)
        self.assertIs(seen[0], mine)
        with self.assertRaises(ValueError):
            tournament.run([Constitution(name="alone")], self.tasks, self.phones, StubModel(), engine)
        with self.assertRaises(ValueError):
            tournament.run([Constitution(name="x"), Constitution(name="x")], self.tasks,
                           self.phones, StubModel(), engine)

    def test_progress(self):
        seen = []
        self.run_all(progress=lambda done, total, row: seen.append((done, total, row)))
        self.assertEqual(len(seen), 42)
        self.assertEqual([s[0] for s in seen], list(range(1, 43)))
        self.assertTrue(all(s[1] == 42 for s in seen))
        self.assertEqual([s[2] for s in seen[:7]],
                         ["alone", "good", "alone@good", "bad", "alone@bad", "slow", "alone@slow"])

    def test_save_stop_and_resume(self):
        full, _ = self.run_all()

        count = [0]

        def stop_after_ten():
            return count[0] >= 10

        engine = StubEngine()
        original = engine.__call__

        def counting(*args, **kw):
            count[0] += 1
            return original(*args, **kw)

        first = tournament.run(self.cons, self.tasks, self.phones, StubModel(), counting, seed=5,
                               out_path=self.path, should_stop=stop_after_ten, save_every_s=0)
        self.assertTrue(first["meta"]["stopped"])
        self.assertIsNone(first["meta"]["finished"])
        self.assertEqual(count[0], 10)
        self.assertFalse(os.path.exists(self.path + ".tmp"))
        with open(self.path, encoding="utf-8") as f:
            on_disk = json.load(f)
        self.assertEqual(on_disk["tasks"], first["tasks"])
        self.assertTrue(10 <= len(on_disk["tasks"]) < 42)
        self.assertTrue(on_disk["meta"]["stopped"])
        rows = rows_by_name(on_disk)
        self.assertTrue(0 < rows["good"]["n"] < 6)

        # Resume: only the missing jobs run, and the result equals an unbroken run.
        engine2 = StubEngine()
        second = tournament.run(self.cons, self.tasks, self.phones, StubModel(), engine2, seed=5,
                                out_path=self.path, save_every_s=0)
        self.assertFalse(second["meta"]["stopped"])
        self.assertEqual(second["meta"]["resumed_records"], len(on_disk["tasks"]))
        self.assertEqual(len(engine.calls) + len(engine2.calls), len(self.run_all()[1].calls))
        self.assertEqual(second["rows"], full["rows"])
        self.assertEqual(second["tasks"], full["tasks"])
        self.assertEqual(second["by_owner_class"], full["by_owner_class"])

        # Run again: nothing is left to do.
        engine3 = StubEngine()
        third = tournament.run(self.cons, self.tasks, self.phones, StubModel(), engine3, seed=5,
                               out_path=self.path)
        self.assertEqual(engine3.calls, [])
        self.assertEqual(third["rows"], full["rows"])

    def test_no_resume_when_the_setup_differs(self):
        self.run_all(out_path=self.path)
        # Another seed: start again.
        engine = StubEngine()
        tournament.run(self.cons, self.tasks, self.phones, StubModel(), engine, seed=6,
                       out_path=self.path)
        self.assertEqual(len(engine.calls), 36)
        # The same ids but another question (a newer generator): start again.
        engine = StubEngine()
        changed = [dataclasses.replace(t, job=dataclasses.replace(t.job, question="Other?"))
                   for t in self.tasks]
        tournament.run(self.cons, changed, self.phones, StubModel(), engine, seed=6,
                       out_path=self.path)
        self.assertEqual(len(engine.calls), 36)
        # Other phones: start again.
        engine = StubEngine()
        tournament.run(self.cons, changed, self.phones[:2] + [dataclasses.replace(self.phones[2], strength=9)],
                       StubModel(), engine, seed=6, out_path=self.path)
        self.assertEqual(len(engine.calls), 36)
        # Other tasks: start again.
        engine = StubEngine()
        tournament.run(self.cons, self.tasks[:4], self.phones, StubModel(), engine, seed=6,
                       out_path=self.path)
        self.assertEqual(len(engine.calls), 24)
        # Same name, other rules: only that constitution (and its baseline) runs again.
        engine = StubEngine()
        changed = [self.cons[0], dataclasses.replace(self.cons[1], copies=3), self.cons[2]]
        results = tournament.run(changed, self.tasks[:4], self.phones, StubModel(), engine,
                                 seed=6, out_path=self.path)
        self.assertEqual({c["name"] for c in engine.calls}, {"bad", "alone"})
        self.assertEqual(len(engine.calls), 8)
        self.assertEqual(results["meta"]["constitutions"]["bad"]["copies"], 3)
        # Fewer constitutions: the rows of the others are not reported.
        engine = StubEngine()
        results = tournament.run(self.cons[:1], self.tasks[:4], self.phones, StubModel(), engine,
                                 seed=6, out_path=self.path)
        self.assertEqual(engine.calls, [])
        self.assertEqual([r["name"] for r in results["rows"]], ["good", "alone", "alone@good"])
        # A broken file is ignored.
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{not json")
        engine = StubEngine()
        tournament.run(self.cons[:1], self.tasks[:2], self.phones, StubModel(), engine, seed=6,
                       out_path=self.path)
        self.assertEqual(len(engine.calls), 6)

    def test_stop_inside_a_job_is_not_recorded(self):
        flag = [False]

        def engine(job, constitution, phones, model, *, should_stop=None, **kw):
            if job.id == "t1":
                flag[0] = True                 # the user presses stop during this job
                assert should_stop()
                return Outcome(job.id, None, "", "stopped", 1.0, 1.0, 1.0, 0, 1, [])
            return Outcome(job.id, "10", "10", "done", 1.0, 1.0, 0.0, 0, 1, [])

        results = tournament.run([Constitution(name="x")], self.tasks, self.phones, StubModel(),
                                 engine, baselines=False, should_stop=lambda: flag[0])
        self.assertTrue(results["meta"]["stopped"])
        self.assertEqual([r["task"] for r in results["tasks"]], ["t0"])

    def test_a_crash_keeps_what_was_done(self):
        def engine(job, constitution, phones, model, **kw):
            if job.id == "t2":
                raise RuntimeError("boom")
            return Outcome(job.id, "10", "10", "done", 1.0, 1.0, 0.0, 0, 1, [])

        with self.assertRaises(RuntimeError):
            tournament.run([Constitution(name="x")], self.tasks, self.phones, StubModel(), engine,
                           baselines=False, out_path=self.path, save_every_s=60)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["tasks"]), 2)

    def test_format_table(self):
        results, _ = self.run_all()
        text = tournament.format_table(results)
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith("name"))
        self.assertIn("gain", lines[0])
        good = [line for line in lines if line.startswith("good ")][0]
        self.assertIn("1.000", good)
        self.assertIn("+1.000", good)
        self.assertTrue(any(line.startswith("alone@slow") for line in lines))
        self.assertIn("By the strength of the asker's phone:", text)
        # An empty or partial result still prints.
        self.assertIn("name", tournament.format_table({"rows": []}))
        partial = tournament.run(self.cons, self.tasks, self.phones, StubModel(), StubEngine(),
                                 should_stop=lambda: True)
        self.assertIn("good", tournament.format_table(partial))

    def test_with_generated_tasks(self):
        """The real test sets go through the tournament with an engine that knows the gold."""
        tasks = evalset.generate_read(4, 3) + evalset.generate_opinion(4, 3)
        gold = {t.id: t.gold for t in tasks}

        def engine(job, constitution, phones, model, **kw):
            assert job.owner in ("ada", "ben", "cy")
            answer = gold[job.id] if len(phones) > 1 else "no idea"
            return Outcome(job.id, answer, "ANSWER: " + answer, "done", 5.0, 9.0, 0.0, 0, 2, [])

        results = tournament.run([Constitution(name="x")], tasks, self.phones, StubModel(), engine)
        rows = rows_by_name(results)
        self.assertEqual(rows["x"]["accuracy"], 1.0)
        self.assertEqual(rows["alone"]["accuracy"], 0.0)
        self.assertEqual(rows["x"]["gain"], 1.0)
        self.assertEqual(sorted(rows["x"]["by_sub"]),
                         sorted({t.sub for t in tasks}))


def stub_neighbours(c):
    """Amendments: one more or one fewer copy, and the check switched."""
    out = [dataclasses.replace(c, copies=c.copies + 1)]
    if c.copies > 1:
        out.append(dataclasses.replace(c, copies=c.copies - 1))
    out.append(dataclasses.replace(c, check="none" if c.check == "peer" else "peer"))
    return out


def rule_engine(job, constitution, phones, model, **kw):
    """Right on 2 of 6 tasks; two copies add 2, a peer check adds 1; each copy costs 10 s."""
    index = int(job.id[1:])
    right = 2 + (2 if constitution.copies >= 2 else 0) + (1 if constitution.check == "peer" else 0)
    answer = str(10 + index) if index < right else "999"
    return Outcome(job.id, answer, answer, "done", 10.0 * constitution.copies, 20.0, 0.0, 0, 2, [])


class TestEvolve(unittest.TestCase):
    def setUp(self):
        self.tasks = make_tasks()
        self.phones = make_phones()
        self.start = Constitution(name="board")

    def test_climbs_to_the_better_neighbour(self):
        results = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), rule_engine,
                                    stub_neighbours, rounds=5)
        json.dumps(results)
        ev = results["evolve"]
        path = ev["trajectory"]
        self.assertEqual([e["change"] for e in path], [None, "copies=2", "check=peer"])
        self.assertEqual([e["changed"] for e in path], [None, "copies", "check"])
        self.assertEqual([round(e["accuracy"], 3) for e in path], [0.333, 0.667, 0.833])
        self.assertEqual([e["round"] for e in path], [0, 1, 2])
        self.assertEqual(path[0]["constitution"]["name"], "board")
        self.assertEqual(path[2]["constitution"]["copies"], 2)
        self.assertEqual(path[2]["constitution"]["check"], "peer")
        self.assertEqual(path[2]["mean_wait_s"], 20.0)
        self.assertEqual(path[2]["objective"], path[2]["accuracy"])
        self.assertEqual(ev["best"], "board+copies=2+check=peer")
        self.assertEqual(ev["rounds_run"], 3)             # the third round found nothing better
        self.assertFalse(ev["stopped"])
        # Every constitution tried is in the table and in the rows, once.
        tried = [e["name"] for e in ev["tried"]]
        self.assertEqual(len(tried), len(set(tried)))
        self.assertEqual(sorted(tried), sorted(r["name"] for r in results["rows"]))
        self.assertEqual(len(tried), 6)
        rules = [json.dumps({k: v for k, v in e["constitution"].items() if k != "name"}, sort_keys=True)
                 for e in ev["tried"]]
        self.assertEqual(len(rules), len(set(rules)))
        text = tournament.format_table(results)
        self.assertIn("Amendment search from board", text)
        self.assertIn("copies=2", text)

    def test_rounds_limit(self):
        results = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), rule_engine,
                                    stub_neighbours, rounds=1)
        self.assertEqual(len(results["evolve"]["trajectory"]), 2)
        self.assertEqual(results["evolve"]["best"], "board+copies=2")

    def test_wait_weight(self):
        # Waiting twice as long costs 0.5 here, more than the 0.333 that two copies gain.
        results = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), rule_engine,
                                    stub_neighbours, rounds=5, wait_weight=0.5)
        ev = results["evolve"]
        self.assertEqual([e["change"] for e in ev["trajectory"]], [None, "check=peer"])
        self.assertAlmostEqual(ev["trajectory"][0]["objective"], 1 / 3.0 - 0.5)
        self.assertAlmostEqual(ev["trajectory"][1]["objective"], 0.5 - 0.5)

    def test_no_better_neighbour(self):
        def flat(job, constitution, phones, model, **kw):
            return Outcome(job.id, "999", "999", "done", 10.0, 20.0, 0.0, 0, 2, [])

        results = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), flat,
                                    stub_neighbours, rounds=3)
        self.assertEqual(len(results["evolve"]["trajectory"]), 1)
        self.assertEqual(results["evolve"]["best"], "board")
        self.assertEqual(len(results["evolve"]["tried"]), 3)

    def test_save_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "evolve.json")
            calls = []

            def engine(*args, **kw):
                calls.append(1)
                return rule_engine(*args, **kw)

            seen = []
            first = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), engine,
                                      stub_neighbours, rounds=5, out_path=path,
                                      progress=lambda d, t, r: seen.append(r))
            n = len(calls)
            self.assertEqual(n, 36)
            self.assertTrue(seen)
            with open(path, encoding="utf-8") as f:
                on_disk = json.load(f)
            self.assertEqual(on_disk["evolve"]["trajectory"], first["evolve"]["trajectory"])
            again = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), engine,
                                      stub_neighbours, rounds=5, out_path=path)
            self.assertEqual(len(calls), n)               # nothing had to be run again
            self.assertEqual(again["evolve"]["trajectory"], first["evolve"]["trajectory"])
            self.assertEqual(again["rows"], first["rows"])

    def test_stop(self):
        count = [0]

        def engine(*args, **kw):
            count[0] += 1
            return rule_engine(*args, **kw)

        results = tournament.evolve(self.start, self.tasks, self.phones, StubModel(), engine,
                                    stub_neighbours, rounds=5, should_stop=lambda: count[0] >= 9)
        self.assertTrue(results["evolve"]["stopped"])
        self.assertEqual(results["evolve"]["best"], "board")
        self.assertEqual(len(results["evolve"]["trajectory"]), 1)


class TestCommandLine(unittest.TestCase):
    """main() with a stub core, so that it does not depend on the real one."""

    def test_main(self):
        presets = {"alone": Constitution(name="alone"), "fast": Constitution(name="fast"),
                   "board": Constitution(name="board", copies=2)}
        made = {}

        class FakeModel:
            pass

        class CachedModel:
            hits = 3

            def __init__(self, inner, path):
                made["cache"] = (inner, path)

        class HttpModel:
            def __init__(self, urls):
                made["urls"] = urls

        def run_job(job, constitution, phones, model, **kw):
            made.setdefault("names", set()).add(constitution.name)
            return Outcome(job.id, "NOT FOUND", "", "done", 4.0, 8.0, 1.0, 0, 2, [])

        stubs = {
            "constitution": pytypes.SimpleNamespace(PRESETS=presets, neighbours=stub_neighbours),
            "phones": pytypes.SimpleNamespace(default_population=make_phones),
            "model": pytypes.SimpleNamespace(FakeModel=FakeModel, CachedModel=CachedModel,
                                             HttpModel=HttpModel),
            "engine": pytypes.SimpleNamespace(run_job=run_job),
        }
        with tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as stack:
            for name, stub in stubs.items():
                stack.enter_context(mock.patch.dict(sys.modules, {"nahil." + name: stub}))
                stack.enter_context(mock.patch.object(nahil, name, stub, create=True))
            out = os.path.join(folder, "r.json")

            def call(*argv):
                stdout, stderr = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    code = tournament.main(list(argv))
                self.assertEqual(code, 0)
                return stdout.getvalue()

            text = call("--read", "5", "--opinion", "5", "--seed", "2", "--fake", "--out", out,
                        "--docs", "8", "--cache", os.path.join(folder, "c.db"))
            self.assertIsInstance(made["cache"][0], FakeModel)
            self.assertEqual(made["names"], {"alone", "fast", "board"})
            self.assertIn("fast", text)
            self.assertIn("alone@board", text)
            with open(out, encoding="utf-8") as f:
                saved = json.load(f)
            self.assertEqual(saved["meta"]["tasks_by_kind"], {"read": 5, "opinion": 5})
            self.assertEqual(saved["meta"]["cache_hits"], 3)
            self.assertEqual(saved["meta"]["tasks_by_sub"]["absent"], 1)
            # Only the absent task is answered rightly by "NOT FOUND".
            self.assertEqual(rows_by_name(saved)["fast"]["correct"], 1)

            text = call("--read", "0", "--opinion", "3", "--constitutions", "board", "--no-baselines",
                        "--urls", "small=http://127.0.0.1:1,mid=http://127.0.0.1:2")
            self.assertEqual(made["urls"], {"small": "http://127.0.0.1:1", "mid": "http://127.0.0.1:2"})
            self.assertNotIn("fast", text)

            text = call("--read", "2", "--opinion", "2", "--fake", "--evolve", "board",
                        "--rounds", "1", "--docs", "8")
            self.assertIn("Amendment search from board", text)

            with self.assertRaises(SystemExit):
                with contextlib.redirect_stderr(io.StringIO()):
                    tournament.main(["--fake", "--constitutions", "nonesuch"])
            with self.assertRaises(SystemExit):
                with contextlib.redirect_stderr(io.StringIO()):
                    tournament.main(["--read", "1"])


if __name__ == "__main__":
    unittest.main()


class SideBySide(unittest.TestCase):
    """Several tasks at once give the same records as one by one."""

    def test_same_records(self):
        from nahil import constitution, engine, evalset, model, phones, tournament
        tasks = list(evalset.generate_read(4, 5, docs_per_pile=8)) + list(evalset.generate_opinion(4, 5))
        cons = [constitution.PRESETS["fast"], constitution.PRESETS["vote"]]
        pop = phones.default_population()
        one = tournament.run(cons, tasks, pop, model.FakeModel(), engine.run_job, seed=5)
        many = tournament.run(cons, tasks, pop, model.FakeModel(), engine.run_job, seed=5, workers=4)
        key = lambda r: (r["row"], r["task"])
        strip = lambda rs: sorted(([(k, v) for k, v in sorted(r.items())] for r in rs), key=lambda kv: str(kv))
        self.assertEqual(len(one["tasks"]), len(many["tasks"]))
        self.assertEqual(strip(one["tasks"]), strip(many["tasks"]))
        self.assertEqual([r["name"] for r in one["rows"]], [r["name"] for r in many["rows"]])
        self.assertEqual([r["correct"] for r in one["rows"]], [r["correct"] for r in many["rows"]])
