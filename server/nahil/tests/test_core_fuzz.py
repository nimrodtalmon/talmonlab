"""Many random jobs: random rules, phones that come and go, a model that answers at random.

The engine must always come to an end, do the same thing twice, and keep its books straight.
"""
import hashlib
import json
import os
import random
import sys
import unittest
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nahil import phones as ph                                # noqa: E402
from nahil import prompts                                     # noqa: E402
from nahil.constitution import OPTIONS, validate              # noqa: E402
from nahil.engine import run_job                              # noqa: E402
from nahil.model import FakeModel                             # noqa: E402
from nahil.types import Constitution, Doc, Job, Reply         # noqa: E402

RUNS = 400
# Runs that once went wrong (found with a much larger RUNS), kept as a guard.
ALSO = [2834, 16686]


def dice(*parts):
    """A number in 0..999 that depends only on the parts."""
    text = json.dumps(parts, sort_keys=True)
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16) % 1000


def random_model(salt):
    def fn(model, messages, max_tokens, seed, temperature):
        kind, fields = prompts.read_back(messages)
        roll = dice(salt, kind, model, seed, fields["blocks"])
        if kind == "extract":
            text = ["NOTHING", "FOUND: the fact number %d" % (roll % 3), "I am not sure",
                    "FOUND: the fact number 1"][roll % 4]
        elif kind in ("check_finding", "check_answer"):
            text = "SUPPORTED" if roll % 3 else "UNSUPPORTED"
        elif kind == "plan":
            text = "- one\n- two"
        elif kind == "answer":
            text = ["thinking\nANSWER: %d" % (roll % 3), "no answer line"][roll % 7 == 0]
        else:
            text = ["because\nANSWER: %d" % (roll % 4), "no answer line"][roll % 9 == 0]
        return Reply(text, 20 + roll % 200, 1 + roll % 40)
    return FakeModel(fn)


def random_rules(rng, i):
    while True:
        c = Constitution(
            name="r%d" % i,
            split=rng.choice(OPTIONS["split"]), lead=rng.choice(OPTIONS["lead"]),
            merge=rng.choice(OPTIONS["merge"]), chunk_words=rng.choice([5, 12, 350]),
            assign=rng.choice(OPTIONS["assign"]), copies=rng.choice([1, 1, 2, 3, 4]),
            check=rng.choice(OPTIONS["check"]), vanish=rng.choice(OPTIONS["vanish"]),
            vanish_timeout_s=rng.choice([0.0, 0.5, 3.0, 60.0]),
            dispute=rng.choice(OPTIONS["dispute"]), redo_max=rng.choice([0, 1, 1, 2]))
        try:
            return validate(c)
        except ValueError:
            pass


def random_phones(rng):
    n = rng.choice([1, 2, 3, 3, 6])
    pop = ph.population([rng.choice(["weak", "mid", "strong"]) for _ in range(n)])
    style = rng.choice(["always", "always", "flaky", "flaky", "short", "mixed"])
    if style == "flaky":
        pop = ph.flaky(pop, rng, 3000.0, rng.choice([2.0, 10.0]), rng.choice([1.0, 5.0]))
    elif style == "short":
        pop = ph.flaky(pop, rng, rng.choice([3.0, 10.0]), 2.0, 1.0)
    elif style == "mixed":
        some = ph.flaky(pop, rng, 3000.0, 3.0, 3.0)
        pop = [a if rng.random() < 0.5 else b for a, b in zip(pop, some)]
    return pop, style


def random_job(rng, i):
    if rng.random() < 0.3:
        return Job("j%d" % i, "m%d" % rng.randint(1, 7), "opinion", "What is it?")
    docs = []
    for d in range(rng.randint(0, 3)):
        paragraphs = [" ".join("w%d" % rng.randint(0, 50) for _ in range(rng.randint(1, 14))) + "."
                      for _ in range(rng.randint(0, 5))]
        docs.append(Doc("d%d" % d, "Doc %d" % d, "\n\n".join(paragraphs)))
    return Job("j%d" % i, "m%d" % rng.randint(1, 7), "read", "What is it?", docs)


class FuzzTest(unittest.TestCase):
    def check(self, out, job, c, pop, model, asked, note):
        self.assertIn(out.status, ("done", "deadline", "failed"), note)
        entries = out.entries
        self.assertEqual([e.n for e in entries], list(range(len(entries))), note)
        self.assertEqual([e.t for e in entries], sorted(e.t for e in entries), note)
        self.assertEqual(entries[-1].kind, "answer", note)
        self.assertEqual(entries[-1].body["status"], out.status, note)
        self.assertEqual(out.calls, len(model.calls), note)
        self.assertEqual(out.human_questions, len(asked), note)
        self.assertEqual(out.human_questions, len([e for e in entries if e.kind == "human"]), note)
        self.assertTrue(-1e-9 <= out.wasted_s <= out.work_s + 1e-6, note)
        self.assertTrue(out.work_s <= out.wait_s * len(pop) + 1e-6, note)
        if out.status == "failed":
            self.assertTrue(entries[-1].body["error"], note)
            self.assertIsNone(out.answer, note)
        if out.answer is not None:
            self.assertEqual(prompts.final_answer(out.full_answer), out.answer, note)
        by_id = dict((p.id, p) for p in pop)
        busy = {}       # phone -> the piece it has claimed and not yet returned
        copies = {}     # piece -> phones that returned a first-round copy
        for e in entries:
            json.dumps(e.body)
            if e.kind == "stop":
                busy.clear()        # the deadline drops whatever is running
            if not e.phone:
                continue
            phone = by_id[e.phone]
            if e.kind == "claim":
                # A phone starts work only while it is online, and one piece at a time.
                # (Entry times are rounded to a millisecond, hence the margin.)
                self.assertTrue(phone.online is None or any(
                    a <= e.t + 0.001 and e.t - 0.001 < b for a, b in phone.online), note)
                self.assertNotIn(e.phone, busy, note)
                busy[e.phone] = e.ref
            elif e.kind == "result" or (e.kind == "vanish" and e.body["what"] in ("extract", "answer")):
                self.assertEqual(busy.pop(e.phone, None), e.ref, note)
                if e.kind == "result" and not e.body.get("redo"):
                    copies.setdefault(e.ref, []).append(e.phone)
            elif e.kind in ("check", "merge", "split"):
                self.assertNotIn(e.phone, busy, note)
            if e.kind in ("result", "check", "merge") and phone.online is not None:
                # A call ends inside an online spell of its phone.
                self.assertTrue(any(a < e.t + 0.001 and e.t - 0.001 <= b for a, b in phone.online),
                                note)
        for piece, who in copies.items():
            self.assertEqual(len(set(who)), len(who), note)
            self.assertTrue(len(who) <= min(c.copies, len(pop)), note)
        if out.status == "done" and job.kind == "read":
            done = set(e.ref for e in entries if e.kind == "result")
            pieces = set(e.ref for e in entries if e.kind == "piece" and "title" in e.body)
            given_up = set(e.ref for e in entries if e.kind == "piece" and "why" in e.body)
            self.assertTrue(pieces - given_up <= done, note)     # every chunk was read

    def test_random_jobs(self):
        seen = {}
        for i in list(range(RUNS)) + [k for k in ALSO if k >= RUNS]:
            rng = random.Random(1000 + i)
            c = random_rules(rng, i)
            pop, style = random_phones(rng)
            job = random_job(rng, i)
            deadline = rng.choice([None, None, None, 0.5, 4.0, 30.0])
            owner = rng.choice([None, "first", "last", "silent"])
            note = "run %d: %s %s %s deadline %s" % (i, c, style, job.kind, deadline)
            outs = []
            for again in range(2):
                asked = []

                def ask(q, asked=asked):
                    asked.append(q)
                    self.assertEqual(q["options"][-1], "NOTHING")
                    self.assertTrue(len(q["options"]) >= 2)
                    return {"first": q["options"][0], "last": q["options"][-1], "silent": None}[owner]
                model = random_model(i)
                out = run_job(job, c, pop, model, seed=i, deadline_s=deadline,
                              ask_owner=None if owner is None else ask)
                self.check(out, job, c, pop, model, asked, note)
                outs.append(out)
            self.assertEqual(asdict(outs[0]), asdict(outs[1]), note)
            if style == "always" and deadline is None:
                self.assertEqual(outs[0].status, "done", note)
            seen[outs[0].status] = seen.get(outs[0].status, 0) + 1
            for kind in set(e.kind for e in outs[0].entries):
                seen[kind] = seen.get(kind, 0) + 1
        # The random jobs must have reached every corner.
        for key in ("done", "deadline", "failed", "split", "piece", "claim", "result", "check",
                    "dispute", "human", "vanish", "retake", "merge"):
            self.assertTrue(seen.get(key, 0) >= 5, (key, seen))


if __name__ == "__main__":
    unittest.main()
