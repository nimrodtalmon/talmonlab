"""Tests of the engine: both job kinds under every rule of a work constitution."""
import json
import os
import random
import sys
import unittest
from dataclasses import asdict, replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nahil import phones as ph                                    # noqa: E402
from nahil import prompts                                         # noqa: E402
from nahil.constitution import PRESETS                            # noqa: E402
from nahil.engine import call_seed, run_job                       # noqa: E402
from nahil.model import FakeModel, fake_reply                     # noqa: E402
from nahil.types import Constitution, Doc, Job, Phone, Reply      # noqa: E402

QUESTION = "What is the lab budget per student for 2026?"
FACT = "The lab budget for 2026 is 1,200 NIS per student."
BUDGET = Doc("a", "Budget", FACT)
TRIP = Doc("b", "Trip", "The bus to Eilat leaves on Sunday morning.")
PARTY = Doc("c", "Party", "Dana brings the cake on Thursday.")

LONG = Doc("d1", "Lab notes", "\n\n".join([
    "The coffee machine broke in March and nobody fixed it.",
    "Students meet every Tuesday at ten in room 12.",
    FACT,
    "The printer is on the second floor near the stairs.",
    "Guests are welcome at the weekly seminar.",
]))
OTHER = Doc("d2", "Trip notes", "\n\n".join([
    "The trip to Eilat leaves on Sunday morning.",
    "Bring a hat and a lot of water.",
    "The bus costs 80 NIS for each person.",
]))


def read_job(docs=None, owner="m1"):
    return Job("j1", owner, "read", QUESTION, list(docs if docs is not None else [BUDGET, TRIP]))


def opinion_job(owner="m1"):
    return Job("j2", owner, "opinion", "What is 17 + 25?")


def even_phones(n, online=None):
    """n phones on which a call of 100 prompt tokens and 10 reply tokens takes 2 seconds.

    p1 is the weakest. Each has a model of its own: "a", "b", "c", ...
    """
    return [Phone(id="p%d" % (i + 1), owner="m%d" % (i + 1), model="abcdefgh"[i],
                  decode_tps=10.0, prefill_tps=100.0, strength=i + 1,
                  online=None if online is None else online[i])
            for i in range(n)]


def scripted(rules=None):
    """A model with fixed token counts (100 in, 10 out). rules[kind](fields, model, seed)
    gives the reply text for a kind of prompt; the other kinds get the built-in reply."""
    rules = rules or {}

    def fn(model, messages, max_tokens, seed, temperature):
        kind, fields = prompts.read_back(messages)
        if kind in rules:
            return Reply(rules[kind](fields, model, seed), 100, 10)
        return Reply(fake_reply(messages), 100, 10)
    return FakeModel(fn)


def found_by(models):
    """An extract rule: these models find the budget fact, the others find nothing."""
    def rule(fields, model, seed):
        if model in models and "budget" in fields["blocks"][0]:
            return "FOUND: The lab budget is 1,200 NIS per student (phone model %s)." % model
        return "NOTHING"
    return rule


def answers(by_model):
    return lambda fields, model, seed: "I think.\nANSWER: %s" % by_model[model]


def kinds(outcome, kind):
    return [e for e in outcome.entries if e.kind == kind]


def rules(name="t", **changes):
    return replace(Constitution(name=name), **changes)


class EngineCase(unittest.TestCase):
    def check_board(self, outcome, phones):
        """What must hold for every outcome."""
        entries = outcome.entries
        self.assertEqual([e.n for e in entries], list(range(len(entries))))
        times = [e.t for e in entries]
        self.assertEqual(times, sorted(times))
        self.assertEqual(entries[0].kind, "job")
        self.assertEqual(entries[-1].kind, "answer")
        self.assertEqual(entries[-1].body["status"], outcome.status)
        self.assertEqual(entries[-1].body["answer"], outcome.answer)
        ids = set(p.id for p in phones) | set([""])
        allowed = set("job split piece claim result check dispute human vanish retake merge "
                      "answer stop".split())
        for e in entries:
            self.assertIn(e.phone, ids)
            self.assertIn(e.kind, allowed)
            json.dumps(e.body)
        self.assertIn(outcome.status, ("done", "stopped", "deadline", "failed"))
        self.assertTrue(0.0 <= outcome.wasted_s <= outcome.work_s + 1e-9)
        if outcome.answer is not None:
            self.assertEqual(prompts.final_answer(outcome.full_answer), outcome.answer)
        # A phone does one call at a time, so no work can take longer than all phones together.
        self.assertTrue(outcome.work_s <= outcome.wait_s * len(phones) + 1e-6)

    def copy_phones(self, outcome):
        """piece -> the phones that returned a first-round copy of it."""
        out = {}
        for e in kinds(outcome, "result"):
            if not e.body.get("redo"):
                out.setdefault(e.ref, []).append(e.phone)
        return out


class PresetsTest(EngineCase):
    def test_every_preset_does_both_jobs(self):
        pop = ph.default_population()
        for name, preset in sorted(PRESETS.items()):
            c = replace(preset, chunk_words=20)
            read = run_job(read_job([LONG, OTHER], owner="m2"), c, pop, FakeModel(),
                           ask_owner=lambda q: q["options"][0])
            self.check_board(read, pop)
            self.assertEqual((name, read.status, read.answer), (name, "done", "1,200"))
            self.assertEqual(len(kinds(read, "piece")), 5)
            opinion = run_job(opinion_job(), preset, pop, FakeModel())
            self.check_board(opinion, pop)
            self.assertEqual((name, opinion.status, opinion.answer), (name, "done", "42"))
            self.assertEqual(len(kinds(opinion, "result")), preset.copies)

    def test_alone_on_one_phone(self):
        for cls in ("weak", "mid", "strong"):
            one = ph.population([cls])
            fake = FakeModel()
            out = run_job(read_job([LONG, OTHER]), replace(PRESETS["alone"], chunk_words=20), one,
                          fake)
            self.check_board(out, one)
            self.assertEqual((out.status, out.answer), ("done", "1,200"))
            self.assertEqual(out.calls, 5 + 1)
            self.assertEqual(out.calls, len(fake.calls))
            self.assertAlmostEqual(out.wait_s, out.work_s)       # one phone: no waiting in line
            self.assertEqual(out.wasted_s, 0.0)
            self.assertEqual(set(e.phone for e in out.entries), set(["", "p1"]))
            out = run_job(opinion_job(), PRESETS["alone"], one, FakeModel())
            self.assertEqual((out.status, out.answer, out.calls), ("done", "42", 1))

    def test_every_preset_works_on_one_phone(self):
        one = ph.population(["mid"])
        for name, preset in sorted(PRESETS.items()):
            out = run_job(read_job(), preset, one, FakeModel())
            self.check_board(out, one)
            self.assertEqual((name, out.status, out.answer), (name, "done", "1,200"))
            out = run_job(opinion_job(), preset, one, FakeModel())
            self.assertEqual((name, out.status, out.answer), (name, "done", "42"))

    def test_the_swarm_is_faster_than_one_phone(self):
        c = replace(PRESETS["fast"], chunk_words=20)
        swarm = run_job(read_job([LONG, OTHER]), c, ph.default_population(), FakeModel())
        alone = run_job(read_job([LONG, OTHER]), c, ph.population(["weak"]), FakeModel())
        self.assertTrue(swarm.wait_s < alone.wait_s)

    def test_two_runs_are_equal(self):
        pop = ph.flaky(ph.default_population(), random.Random(3), 500.0, 6.0, 2.0)
        for name, preset in sorted(PRESETS.items()):
            c = replace(preset, chunk_words=20, vanish_timeout_s=1.0)
            runs = [run_job(read_job([LONG, OTHER], owner="m4"), c, pop, FakeModel(), seed=5,
                            ask_owner=lambda q: q["options"][-1]) for _ in range(2)]
            self.assertEqual(asdict(runs[0]), asdict(runs[1]), name)
            self.check_board(runs[0], pop)
            runs = [run_job(opinion_job(), preset, pop, FakeModel(), seed=5) for _ in range(2)]
            self.assertEqual(asdict(runs[0]), asdict(runs[1]), name)

    def test_empty_pile(self):
        fake = FakeModel()
        out = run_job(read_job([]), PRESETS["board"], ph.default_population(), fake)
        self.assertEqual((out.status, out.answer, out.calls, out.wait_s),
                         ("done", "NOT FOUND", 0, 0.0))
        self.assertEqual(fake.calls, [])

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            run_job(read_job(), PRESETS["fast"], [], FakeModel())
        with self.assertRaises(ValueError):
            run_job(read_job(), rules(check="majority"), even_phones(2), FakeModel())
        with self.assertRaises(ValueError):
            run_job(Job("j", "m1", "dance", "q"), PRESETS["fast"], even_phones(2), FakeModel())
        with self.assertRaises(ValueError):
            run_job(read_job(), PRESETS["fast"], even_phones(1) + even_phones(1), FakeModel())


class CopiesTest(EngineCase):
    def test_copies_are_never_on_the_same_phone(self):
        pops = [ph.default_population(), ph.population(["weak", "mid", "strong"]),
                ph.flaky(ph.default_population(), random.Random(11), 500.0, 5.0, 2.0)]
        for pop in pops:
            for assign in ("claim", "deal", "deal_strength", "lot"):
                for copies in (2, 3):
                    for vanish in ("wait", "retake"):
                        c = rules(assign=assign, copies=copies, check="majority", chunk_words=20,
                                  dispute="redo", vanish=vanish, vanish_timeout_s=1.0)
                        out = run_job(read_job([LONG, OTHER]), c, pop, FakeModel(), seed=2)
                        self.assertEqual(out.status, "done")
                        by_piece = self.copy_phones(out)
                        self.assertEqual(len(by_piece), 5)
                        for piece, who in by_piece.items():
                            self.assertEqual(len(who), copies, (piece, who))
                            self.assertEqual(len(set(who)), copies, (piece, who))
                        out = run_job(opinion_job(), c, pop, FakeModel(), seed=2)
                        who = self.copy_phones(out)["answer"]
                        self.assertEqual((len(who), len(set(who))), (copies, copies))

    def test_fewer_phones_than_copies(self):
        two = even_phones(2)
        for assign in ("claim", "deal"):
            c = rules(assign=assign, copies=3, check="majority")
            out = run_job(read_job(), c, two, scripted())
            self.check_board(out, two)
            self.assertEqual(out.answer, "1,200")
            for piece, who in self.copy_phones(out).items():
                self.assertEqual(sorted(who), ["p1", "p2"])
        out = run_job(opinion_job(), rules(copies=4, check="majority"), two, scripted())
        self.assertEqual((out.answer, len(kinds(out, "result"))), ("42", 2))

    def test_deal_goes_round_in_phone_order(self):
        three = even_phones(3)
        out = run_job(read_job([BUDGET, TRIP, PARTY], owner="m2"), rules(assign="deal"), three,
                      scripted())
        self.assertEqual([e.body["to"] for e in kinds(out, "piece")], [["p1"], ["p2"], ["p3"]])
        self.assertEqual([(e.ref, e.phone) for e in kinds(out, "result")],
                         [("a#0", "p1"), ("b#0", "p2"), ("c#0", "p3")])
        self.assertEqual(out.wait_s, 4.0)

    def test_claim_starts_with_the_asker(self):
        three = even_phones(3)
        out = run_job(opinion_job(owner="m3"), rules(assign="claim"), three, scripted())
        self.assertEqual([e.phone for e in kinds(out, "result")], ["p3"])
        out = run_job(read_job(owner="m2"), rules(assign="claim"), three, scripted())
        self.assertEqual([(e.ref, e.phone) for e in kinds(out, "claim")],
                         [("a#0", "p2"), ("b#0", "p3")])

    def test_deal_strength_follows_speed(self):
        pop = ph.default_population()
        docs = [Doc("d%d" % i, "T%d" % i, "word " * 8) for i in range(14)]
        out = run_job(read_job(docs), rules(assign="deal_strength"), pop, FakeModel())
        count = dict((p.id, 0) for p in pop)
        for e in kinds(out, "piece"):
            count[e.body["to"][0]] += 1
        # decode speeds 20, 30, 12, 30, 20, 30: 14 pieces fall 2, 3, 1, 3, 2, 3
        self.assertEqual([count[p.id] for p in pop], [2, 3, 1, 3, 2, 3])

    def test_lot_gives_every_phone_the_same_number(self):
        pop = ph.default_population()
        docs = [Doc("d%d" % i, "T%d" % i, "word " * 8) for i in range(12)]
        deals = []
        for seed in (1, 2):
            out = run_job(read_job(docs), rules(assign="lot", copies=2), pop, FakeModel(), seed=seed)
            self.assertEqual(out.status, "done")
            count = dict((p.id, 0) for p in pop)
            pieces = kinds(out, "piece")
            for e in pieces:
                self.assertEqual(len(set(e.body["to"])), 2)       # two phones, never the same
                for to in e.body["to"]:
                    count[to] += 1
            # 12 pieces, two copies each, six phones: four readings each
            self.assertEqual(sorted(count.values()), [4] * 6)
            deals.append([tuple(e.body["to"]) for e in pieces])
        self.assertNotEqual(deals[0], deals[1])                   # another job, another lot

    def test_sampling(self):
        self.assertEqual(call_seed(0, "a#0", 0, 0), call_seed(0, "a#0", 0, 0))
        self.assertEqual(call_seed(7, "d1#2", 1, 0), 946950121)       # the same on every platform
        fake = FakeModel()
        run_job(read_job([LONG, OTHER]), replace(PRESETS["board"], chunk_words=20),
                ph.default_population(), fake, seed=1)
        self.assertEqual(set(c["temperature"] for c in fake.calls), set([0.0]))
        self.assertEqual(len(set(c["seed"] for c in fake.calls)), len(fake.calls))
        fake2 = FakeModel()
        run_job(read_job([LONG, OTHER]), replace(PRESETS["board"], chunk_words=20),
                ph.default_population(), fake2, seed=2)
        self.assertNotEqual([c["seed"] for c in fake.calls], [c["seed"] for c in fake2.calls])
        fake = FakeModel()
        run_job(read_job(), PRESETS["vote"], ph.default_population(), fake, seed=1)
        temps = {}
        for c in fake.calls:
            temps.setdefault(prompts.read_back(c["messages"])[0], set()).add(c["temperature"])
        self.assertEqual(temps, {"extract": set([0.7]), "merge_read": set([0.0])})
        self.assertEqual(len(set(c["seed"] for c in fake.calls)), len(fake.calls))


class AccountingTest(EngineCase):
    def test_one_phone_by_hand(self):
        one = even_phones(1)
        model = scripted()
        out = run_job(read_job(), PRESETS["alone"], one, model)
        # extract a#0 0-2, extract b#0 2-4, merge 4-6
        self.assertEqual((out.wait_s, out.work_s, out.wasted_s, out.calls), (6.0, 6.0, 0.0, 3))
        self.assertEqual([(e.kind, e.t) for e in out.entries if e.phone == "p1"],
                         [("job", 0.0), ("claim", 0.0), ("result", 2.0), ("claim", 2.0),
                          ("result", 4.0), ("merge", 6.0)])
        self.assertEqual(out.answer, "1,200")
        self.assertEqual(len(model.calls), 3)

    def test_two_phones_by_hand(self):
        two = even_phones(2)
        out = run_job(read_job(), PRESETS["fast"], two, scripted())
        # both extracts 0-2 side by side, merge by the asker 2-4
        self.assertEqual((out.wait_s, out.work_s, out.wasted_s, out.calls), (4.0, 6.0, 0.0, 3))
        self.assertEqual(kinds(out, "merge")[0].phone, "p1")
        out = run_job(read_job(), PRESETS["board"], two, scripted())
        # extracts 0-2, p2 checks the finding of p1 2-4, merge 4-6
        self.assertEqual((out.wait_s, out.work_s, out.wasted_s, out.calls), (6.0, 8.0, 0.0, 4))
        check = kinds(out, "check")[0]
        self.assertEqual((check.phone, check.body["of"], check.body["verdict"], check.t),
                         ("p2", "p1", "supported", 4.0))

    def test_speeds_set_the_time(self):
        slow = [Phone("p1", "m1", "a", decode_tps=5.0, prefill_tps=50.0, strength=1)]
        out = run_job(opinion_job(), PRESETS["alone"], slow, scripted())
        self.assertEqual((out.wait_s, out.work_s), (100 / 50.0 + 10 / 5.0, 4.0))

    def test_opinion_by_hand(self):
        three = even_phones(3)
        out = run_job(opinion_job(), rules(copies=3, assign="deal", merge="lead"), three, scripted())
        # three answers 0-2, the lead merges them 2-4
        self.assertEqual((out.wait_s, out.work_s, out.wasted_s, out.calls), (4.0, 8.0, 0.0, 4))
        self.assertEqual(out.answer, "42")
        out = run_job(opinion_job(), rules(copies=3, assign="deal", merge="majority"), three,
                      scripted())
        self.assertEqual((out.wait_s, out.work_s, out.calls), (2.0, 6.0, 3))


class MajorityTest(EngineCase):
    def test_accept(self):
        three = even_phones(3)
        c = rules(assign="deal", copies=3, check="majority")
        out = run_job(read_job([BUDGET]), c, three, scripted({"extract": found_by("ab")}))
        self.check_board(out, three)
        check = kinds(out, "check")[0]
        self.assertEqual((check.body["verdict"], check.body["of"], check.body["agree"]),
                         ("accepted", "p2", 2))        # the text of the stronger of the two
        merge = kinds(out, "merge")[0]
        self.assertEqual(merge.body["findings"], 1)
        self.assertEqual((out.answer, out.calls), ("1,200", 4))
        self.assertEqual((out.work_s, out.wasted_s), (8.0, 2.0))    # the copy that said NOTHING
        self.assertEqual(kinds(out, "dispute"), [])

    def test_reject(self):
        three = even_phones(3)
        c = rules(assign="deal", copies=3, check="majority")
        out = run_job(read_job([BUDGET]), c, three, scripted({"extract": found_by("a")}))
        self.assertEqual(kinds(out, "check")[0].body["verdict"], "rejected")
        self.assertEqual((out.answer, out.calls), ("NOT FOUND", 3))
        self.assertEqual((out.work_s, out.wasted_s, out.wait_s), (6.0, 2.0, 2.0))

    def test_split_is_a_dispute(self):
        two = even_phones(2)
        c = rules(assign="deal", copies=2, check="majority", dispute="drop")
        out = run_job(read_job([BUDGET]), c, two, scripted({"extract": found_by("a")}))
        self.check_board(out, two)
        self.assertEqual(kinds(out, "check")[0].body["verdict"], "split")
        self.assertEqual(len(kinds(out, "dispute")), 1)
        self.assertEqual((out.answer, out.calls), ("NOT FOUND", 2))
        self.assertEqual((out.work_s, out.wasted_s), (4.0, 4.0))

    def test_opinion_majority(self):
        three = even_phones(3)
        c = rules(assign="deal", copies=3, check="majority", merge="majority")
        model = scripted({"answer": answers({"a": "42", "b": "41", "c": "42.0"})})
        out = run_job(opinion_job(), c, three, model)
        self.check_board(out, three)
        self.assertEqual((out.answer, out.wasted_s, out.calls), ("42.0", 2.0, 3))
        self.assertEqual(kinds(out, "merge")[0].body["of"], "p3")    # the strongest of those who agree
        c = replace(c, dispute="drop")
        model = scripted({"answer": answers({"a": "40", "b": "41", "c": "42"})})
        out = run_job(opinion_job(), c, three, model)
        self.assertEqual((out.status, out.answer, out.full_answer), ("done", None, ""))
        self.assertEqual((out.work_s, out.wasted_s), (6.0, 6.0))

    def test_merge_majority_tie_goes_to_the_strongest(self):
        four = even_phones(4)
        c = rules(assign="deal", copies=4, check="none", merge="majority")
        model = scripted({"answer": answers({"a": "7", "b": "8", "c": "7", "d": "8"})})
        out = run_job(opinion_job(), c, four, model)
        self.assertEqual((out.answer, out.calls), ("8", 4))
        c = replace(c, merge="lead")
        out = run_job(opinion_job(), c, four, model)
        self.assertEqual(out.calls, 5)
        self.assertEqual(kinds(out, "merge")[0].phone, "p1")


class DisputeTest(EngineCase):
    """Peer check that always fails, and split votes, under each way to settle a dispute."""

    FAIL = {"check_finding": lambda f, m, s: "UNSUPPORTED",
            "check_answer": lambda f, m, s: "UNSUPPORTED"}

    def peer(self, dispute, phones, **more):
        model = scripted(dict(self.FAIL, **more.pop("rules", {})))
        c = rules(assign="deal", check="peer", dispute=dispute, **more.pop("change", {}))
        out = run_job(read_job([BUDGET]), c, phones, model, **more)
        self.check_board(out, phones)
        return out

    def test_drop(self):
        out = self.peer("drop", even_phones(3))
        self.assertEqual((out.answer, out.calls, out.human_questions), ("NOT FOUND", 2, 0))
        self.assertEqual((out.work_s, out.wasted_s), (4.0, 2.0))    # the check is work, not waste
        self.assertEqual(kinds(out, "dispute")[0].body["how"], "drop")

    def test_redo(self):
        out = self.peer("redo", even_phones(3))
        results = kinds(out, "result")
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].phone, "p1")
        self.assertTrue(results[1].body["redo"])
        self.assertNotEqual(results[1].phone, "p1")
        self.assertEqual(len(kinds(out, "check")), 1)               # the redo is not checked again
        # extract, check, redo, merge; the first extract was replaced
        self.assertEqual((out.answer, out.calls, out.work_s, out.wasted_s), ("1,200", 4, 8.0, 2.0))

    def test_redo_needs_another_phone_and_a_redo_left(self):
        out = self.peer("redo", even_phones(3), change={"redo_max": 0})
        self.assertEqual((out.answer, out.calls), ("NOT FOUND", 2))
        self.assertIn("dropped", kinds(out, "dispute")[0].body["then"])
        # Two phones, two copies: nobody is left who has not done the piece.
        two = even_phones(2)
        c = rules(assign="deal", copies=2, check="majority", dispute="redo")
        out = run_job(read_job([BUDGET]), c, two, scripted({"extract": found_by("a")}))
        self.assertEqual((out.answer, out.calls), ("NOT FOUND", 2))

    def test_redo_result_nothing_stands(self):
        out = self.peer("redo", even_phones(3), rules={"extract": found_by("a")})
        self.assertEqual((out.answer, out.calls), ("NOT FOUND", 3))

    def test_strongest_redoes(self):
        out = self.peer("strongest", even_phones(3))
        results = kinds(out, "result")
        self.assertEqual([r.phone for r in results], ["p1", "p3"])
        self.assertTrue(results[1].body["redo"])
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("1,200", 4, 2.0))

    def test_strongest_online_redoes(self):
        phones = even_phones(3, online=[None, None, [(100.0, 200.0)]])
        out = self.peer("strongest", phones)
        self.assertEqual([r.phone for r in kinds(out, "result")], ["p1", "p2"])

    def test_strongest_own_result_stands(self):
        # One phone only is online at first... no: the strongest phone itself is the author.
        phones = [even_phones(3)[2]] + even_phones(2)       # p3 is dealt the piece
        out = self.peer("strongest", phones)
        self.assertEqual([r.phone for r in kinds(out, "result")], ["p3"])
        self.assertIn("p3", kinds(out, "dispute")[0].body["then"])
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("1,200", 3, 0.0))

    def test_ask_owner(self):
        asked = []

        def owner(q):
            asked.append(q)
            return q["options"][0]
        out = self.peer("ask_owner", even_phones(3), ask_owner=owner)
        self.assertEqual((out.human_questions, len(asked)), (1, 1))
        q = asked[0]
        self.assertEqual(sorted(q), ["job", "options", "piece", "question"])
        self.assertEqual((q["job"], q["piece"], q["options"][-1]), ("j1", "a#0", "NOTHING"))
        self.assertEqual(len(q["options"]), 2)
        self.assertTrue(q["question"])
        human = kinds(out, "human")[0]
        self.assertEqual(human.body["chosen"], q["options"][0])
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("1,200", 3, 0.0))
        self.assertEqual(out.wait_s, 6.0)                   # asking takes no simulated time

    def test_ask_owner_says_nothing_or_none(self):
        for reply in ("NOTHING", None, "something else"):
            out = self.peer("ask_owner", even_phones(3), ask_owner=lambda q: reply)
            self.assertEqual((out.answer, out.human_questions, out.wasted_s),
                             ("NOT FOUND", 1, 2.0), reply)
        out = self.peer("ask_owner", even_phones(3))        # nobody to ask
        self.assertEqual((out.answer, out.human_questions, out.wasted_s), ("NOT FOUND", 0, 2.0))
        self.assertEqual(kinds(out, "human"), [])

    def test_split_vote_each_way(self):
        three = even_phones(3)
        model_rules = {"extract": found_by("ac")}

        def run(dispute, **more):
            c = rules(assign="deal", copies=2, check="majority", dispute=dispute)
            out = run_job(read_job([BUDGET]), c, three, scripted(model_rules), **more)
            self.check_board(out, three)
            self.assertEqual(self.copy_phones(out)["a#0"], ["p1", "p2"])
            return out
        out = run("drop")
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("NOT FOUND", 2, 4.0))
        out = run("redo")
        self.assertEqual([r.phone for r in kinds(out, "result")], ["p1", "p2", "p3"])
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("1,200", 4, 4.0))
        out = run("strongest")
        self.assertEqual([r.phone for r in kinds(out, "result")], ["p1", "p2", "p3"])
        self.assertEqual((out.answer, out.calls), ("1,200", 4))
        out = run("ask_owner", ask_owner=lambda q: q["options"][0])
        self.assertEqual((out.answer, out.calls, out.human_questions, out.wasted_s),
                         ("1,200", 3, 1, 2.0))
        out = run("ask_owner", ask_owner=lambda q: "NOTHING")
        self.assertEqual((out.answer, out.calls, out.human_questions, out.wasted_s),
                         ("NOT FOUND", 2, 1, 2.0))

    def test_split_vote_strongest_has_a_copy(self):
        two = even_phones(2)
        c = rules(assign="deal", copies=2, check="majority", dispute="strongest")
        out = run_job(read_job([BUDGET]), c, two, scripted({"extract": found_by("b")}))
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("1,200", 3, 2.0))
        out = run_job(read_job([BUDGET]), c, two, scripted({"extract": found_by("a")}))
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("NOT FOUND", 2, 2.0))

    def test_opinion_disputes(self):
        four = even_phones(4)
        model = scripted({"answer": answers({"a": "40", "b": "41", "c": "42", "d": "43"})})

        def run(dispute, **more):
            c = rules(assign="deal", copies=3, check="majority", dispute=dispute)
            out = run_job(opinion_job(), c, four, model, **more)
            self.check_board(out, four)
            return out
        out = run("drop")
        self.assertEqual((out.answer, out.calls, out.wasted_s), (None, 3, 6.0))
        out = run("redo")
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("43", 4, 6.0))
        self.assertEqual(kinds(out, "result")[-1].phone, "p4")
        out = run("strongest")
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("43", 4, 6.0))
        asked = []

        def owner(q):
            asked.append(q)
            return "41"
        out = run("ask_owner", ask_owner=owner)
        self.assertEqual(asked[0]["options"], ["40", "41", "42", "NOTHING"])
        self.assertEqual(asked[0]["piece"], "answer")
        self.assertEqual((out.answer, out.calls, out.human_questions, out.wasted_s),
                         ("41", 3, 1, 4.0))

    def test_opinion_peer_check_fails(self):
        three = even_phones(3)
        model = scripted(dict(self.FAIL, answer=answers({"a": "40", "b": "41", "c": "42"})))
        out = run_job(opinion_job(), rules(check="peer", dispute="drop"), three, model)
        self.assertEqual((out.answer, out.calls, out.wasted_s), (None, 2, 2.0))
        out = run_job(opinion_job(), rules(check="peer", dispute="redo"), three, model)
        self.assertEqual(kinds(out, "result")[1].phone, "p2")
        self.assertEqual((out.answer, out.calls, out.wasted_s), ("41", 3, 2.0))
        out = run_job(opinion_job(), rules(check="peer", dispute="strongest"), three, model)
        self.assertEqual((out.answer, out.calls), ("42", 3))


class LeadTest(EngineCase):
    def test_the_lead_plans_and_merges(self):
        pop = ph.default_population()
        fake = FakeModel()
        out = run_job(read_job([LONG, OTHER], owner="m5"), replace(PRESETS["foreman"], chunk_words=20),
                      pop, fake)
        self.check_board(out, pop)
        split = kinds(out, "split")[0]
        self.assertEqual((split.phone, split.body["how"], split.body["hints"]),
                         ("p3", "phone", ["lab", "budget", "student"]))
        self.assertEqual(prompts.read_back(fake.calls[0]["messages"])[0], "plan")
        self.assertEqual(fake.calls[0]["model"], "qwen3.5-4b")
        extracts = [c for c in fake.calls if prompts.read_back(c["messages"])[0] == "extract"]
        self.assertEqual(len(extracts), 5)
        for c in extracts:
            self.assertIn("we need these facts:\n- lab\n- budget\n- student", c["messages"][0]["content"])
        self.assertEqual(kinds(out, "merge")[0].phone, "p3")
        self.assertTrue(all(e.t >= split.t for e in kinds(out, "claim")))

    def test_asker_leads(self):
        pop = ph.default_population()
        out = run_job(read_job(owner="m5"), PRESETS["fast"], pop, FakeModel())
        self.assertEqual((out.entries[0].phone, kinds(out, "merge")[0].phone), ("p5", "p5"))
        out = run_job(read_job(owner="a stranger"), PRESETS["fast"], pop, FakeModel())
        self.assertEqual(kinds(out, "merge")[0].phone, "p1")        # the first phone stands in

    def test_the_strongest_online_stands_in_for_the_lead(self):
        phones = even_phones(3, online=[None, None, [(0.0, 2.0)]])
        c = rules(lead="strongest", assign="deal")
        out = run_job(read_job([BUDGET, TRIP, PARTY]), c, phones, scripted())
        self.check_board(out, phones)
        self.assertEqual(out.entries[0].body["lead"], "p3")
        self.assertEqual(kinds(out, "merge")[0].phone, "p2")
        self.assertEqual((out.wait_s, out.answer), (4.0, "1,200"))

    def test_nobody_online_the_merge_waits_for_the_first_to_return(self):
        phones = even_phones(2, online=[[(0.0, 2.0), (30.0, 99.0)], [(0.0, 2.0), (20.0, 99.0)]])
        out = run_job(read_job(), rules(lead="asker"), phones, scripted())
        self.assertEqual(kinds(out, "merge")[0].phone, "p2")
        self.assertEqual((out.status, out.wait_s), ("done", 22.0))


class VanishTest(EngineCase):
    def phones(self):
        # p1 leaves after one second and is back at 50. p2 (the asker's) is always there.
        return even_phones(2, online=[[(0.0, 1.0), (50.0, 1000.0)], None])

    def test_wait(self):
        phones = self.phones()
        model = scripted()
        out = run_job(read_job(owner="m2"), rules(vanish="wait"), phones, model)
        self.check_board(out, phones)
        vanish = kinds(out, "vanish")
        self.assertEqual([(e.phone, e.ref, e.t, e.body["then"]) for e in vanish],
                         [("p1", "b#0", 1.0, "wait")])
        self.assertEqual(kinds(out, "retake"), [])
        # p2: a#0 0-2. p1: b#0 cut at 1, again 50-52. p2 merges 52-54.
        self.assertEqual((out.status, out.answer, out.wait_s), ("done", "1,200", 54.0))
        self.assertEqual((out.work_s, out.wasted_s), (7.0, 1.0))
        self.assertEqual((out.calls, len(model.calls)), (3, 3))     # the restart asks nothing new
        self.assertEqual([(e.phone, e.body["how"]) for e in kinds(out, "claim") if e.ref == "b#0"],
                         [("p1", "claim"), ("p1", "restart")])

    def test_retake(self):
        phones = self.phones()
        model = scripted()
        c = rules(vanish="retake", vanish_timeout_s=5.0)
        out = run_job(read_job(owner="m2"), c, phones, model)
        self.check_board(out, phones)
        self.assertEqual(len(kinds(out, "vanish")), 1)
        retake = kinds(out, "retake")
        self.assertEqual([(e.ref, e.t, e.body["from"], e.body["to"]) for e in retake],
                         [("b#0", 6.0, "p1", "open")])
        # p1 cut at 1, the piece is open at 6, p2 does it 6-8 and merges 8-10.
        self.assertEqual((out.status, out.answer, out.wait_s), ("done", "1,200", 10.0))
        self.assertEqual((out.work_s, out.wasted_s, out.calls), (7.0, 1.0, 4))
        self.assertEqual([e.phone for e in kinds(out, "result")], ["p2", "p2"])

    def test_retake_of_a_dealt_piece(self):
        phones = self.phones()
        c = rules(assign="deal", vanish="retake", vanish_timeout_s=5.0)
        out = run_job(read_job(owner="m2"), c, phones, scripted())
        self.check_board(out, phones)
        self.assertEqual([(e.ref, e.body["from"], e.body["to"]) for e in kinds(out, "retake")],
                         [("a#0", "p1", "p2")])
        self.assertEqual((out.status, out.answer, out.wait_s, out.wasted_s),
                         ("done", "1,200", 10.0, 1.0))

    def test_back_before_the_timeout(self):
        phones = even_phones(2, online=[[(0.0, 1.0), (3.0, 1000.0)], None])
        c = rules(vanish="retake", vanish_timeout_s=5.0)
        out = run_job(read_job(owner="m2"), c, phones, scripted())
        self.assertEqual(kinds(out, "retake"), [])
        self.assertEqual((out.wait_s, out.wasted_s), (7.0, 1.0))    # p1 again 3-5, merge 5-7

    def test_an_offline_phone_takes_nothing(self):
        phones = even_phones(2, online=[None, [(10.0, 20.0)]])
        out = run_job(read_job(), PRESETS["fast"], phones, scripted())
        self.assertEqual(set(e.phone for e in out.entries), set(["", "p1"]))
        self.assertEqual(out.wait_s, 6.0)

    def test_time_jumps_to_the_next_return(self):
        phones = even_phones(1, online=[[(40.0, 100.0)]])
        out = run_job(read_job(), PRESETS["alone"], phones, scripted())
        self.assertEqual((out.status, out.wait_s, out.work_s), ("done", 46.0, 6.0))

    def test_vanish_in_a_check_and_in_a_merge(self):
        # p2 checks 2-4 but leaves at 3; with retake p3 takes the check over.
        phones = even_phones(3, online=[None, [(0.0, 3.0)], [(8.0, 1000.0)]])
        c = rules(assign="deal", check="peer", vanish="retake", vanish_timeout_s=2.0)
        out = run_job(read_job([BUDGET]), c, phones, scripted())
        self.check_board(out, phones)
        self.assertEqual([(e.phone, e.body["what"]) for e in kinds(out, "vanish")],
                         [("p2", "check")])
        self.assertEqual(kinds(out, "check")[0].phone, "p3")
        self.assertEqual((out.status, out.answer, out.wait_s, out.wasted_s),
                         ("done", "1,200", 12.0, 1.0))
        # The lead (p2, strongest) leaves in the middle of the merge; p1 takes it over.
        phones = even_phones(2, online=[None, [(0.0, 3.0)]])
        c = rules(lead="strongest", vanish="retake", vanish_timeout_s=5.0)
        out = run_job(read_job(), c, phones, scripted())
        self.assertEqual([(e.phone, e.body["what"]) for e in kinds(out, "vanish")],
                         [("p2", "merge")])
        self.assertEqual((kinds(out, "merge")[0].phone, out.wait_s, out.wasted_s),
                         ("p1", 10.0, 1.0))

    def test_all_offline_for_ever(self):
        phones = even_phones(2, online=[[], []])
        out = run_job(read_job(), PRESETS["board"], phones, scripted())
        self.check_board(out, phones)
        self.assertEqual((out.status, out.answer, out.full_answer, out.calls),
                         ("failed", None, "", 0))
        self.assertIn("none returns", out.entries[-1].body["error"])
        # They leave in the middle and never return.
        for vanish in ("wait", "retake"):
            phones = even_phones(2, online=[[(0.0, 1.0)], [(0.0, 3.0)]])
            out = run_job(read_job(), rules(vanish=vanish), phones, scripted())
            self.check_board(out, phones)
            self.assertEqual((out.status, out.answer), ("failed", None))
            self.assertTrue(out.wasted_s > 0)
            self.assertTrue(out.entries[-1].body["error"])

    def test_one_leaves_for_ever(self):
        phones = even_phones(2, online=[[(0.0, 1.0)], None])
        out = run_job(read_job(owner="m2"), rules(vanish="wait"), phones, scripted())
        self.assertEqual(out.status, "failed")
        self.assertIn("p1", out.entries[-1].body["error"])
        out = run_job(read_job(owner="m2"), rules(vanish="retake", vanish_timeout_s=5.0), phones,
                      scripted())
        self.assertEqual((out.status, out.answer), ("done", "1,200"))

    def test_a_copy_nobody_can_take_is_given_up(self):
        # Two copies, but p1 leaves for ever: p2 cannot do both copies of a piece.
        phones = even_phones(2, online=[[(0.0, 1.0)], None])
        c = rules(copies=2, check="majority", vanish="retake", vanish_timeout_s=5.0)
        out = run_job(read_job([BUDGET], owner="m2"), c, phones, scripted())
        self.check_board(out, phones)
        self.assertEqual((out.status, out.answer), ("done", "1,200"))
        self.assertEqual(self.copy_phones(out)["a#0"], ["p2"])

    def test_flaky_phones_still_finish(self):
        pop = ph.flaky(ph.default_population(), random.Random(1), 2000.0, 4.0, 3.0)
        for name, preset in sorted(PRESETS.items()):
            if preset.vanish != "retake":
                continue
            c = replace(preset, chunk_words=20, vanish_timeout_s=2.0)
            out = run_job(read_job([LONG, OTHER]), c, pop, FakeModel(),
                          ask_owner=lambda q: q["options"][0])
            self.check_board(out, pop)
            self.assertEqual((name, out.status), (name, "done"))


class EndTest(EngineCase):
    def test_deadline(self):
        one = even_phones(1)
        out = run_job(read_job([BUDGET, TRIP, PARTY]), PRESETS["alone"], one, scripted(),
                      deadline_s=5.0)
        self.check_board(out, one)
        # extracts 0-2 and 2-4, the third is cut at 5, merge 5-7
        self.assertEqual((out.status, out.answer, out.wait_s), ("deadline", "1,200", 7.0))
        self.assertEqual((out.work_s, out.wasted_s, out.calls), (7.0, 1.0, 4))
        stop = kinds(out, "stop")[0]
        self.assertEqual((stop.t, stop.body["why"], stop.body["dropped"]), (5.0, "deadline", 1))

    def test_deadline_with_nothing_accepted(self):
        one = even_phones(1)
        out = run_job(read_job(), PRESETS["alone"], one, scripted(), deadline_s=1.0)
        self.assertEqual((out.status, out.answer, out.wait_s, out.wasted_s),
                         ("deadline", "NOT FOUND", 1.0, 1.0))
        out = run_job(opinion_job(), PRESETS["alone"], one, scripted(), deadline_s=1.0)
        self.assertEqual((out.status, out.answer, out.wait_s), ("deadline", None, 1.0))

    def test_deadline_unchecked_findings_are_left_out(self):
        two = even_phones(2)
        out = run_job(read_job(), PRESETS["board"], two, scripted(), deadline_s=3.0)
        self.assertEqual((out.status, out.answer), ("deadline", "NOT FOUND"))
        out = run_job(read_job(), PRESETS["board"], two, scripted(), deadline_s=4.0)
        self.assertEqual((out.status, out.answer, out.wait_s), ("done", "1,200", 6.0))

    def test_a_late_deadline_changes_nothing(self):
        two = even_phones(2)
        free = run_job(read_job(), PRESETS["board"], two, scripted())
        for deadline in (5.0, 6.0, 100.0):      # 5: the merge is already running
            out = run_job(read_job(), PRESETS["board"], two, scripted(), deadline_s=deadline)
            self.assertEqual(asdict(out), asdict(free))

    def test_opinion_deadline_keeps_the_answers_so_far(self):
        phones = [Phone("p1", "m1", "a", 10.0, 100.0, 1), Phone("p2", "m2", "b", 5.0, 50.0, 2)]
        c = rules(assign="deal", copies=2, check="none", merge="majority")
        model = scripted({"answer": answers({"a": "40", "b": "41"})})
        out = run_job(opinion_job(), c, phones, model, deadline_s=3.0)
        self.assertEqual((out.status, out.answer, out.wait_s, out.wasted_s),
                         ("deadline", "40", 3.0, 3.0))

    def test_should_stop(self):
        pop = ph.default_population()
        polls = []

        def stop():
            polls.append(1)
            return len(polls) >= 4
        out = run_job(read_job([LONG, OTHER]), replace(PRESETS["board"], chunk_words=20), pop,
                      FakeModel(), should_stop=stop)
        self.check_board(out, pop)
        self.assertEqual((out.status, out.answer, out.full_answer), ("stopped", None, ""))
        self.assertEqual(len(polls), 4)
        self.assertEqual([e.kind for e in out.entries[-2:]], ["stop", "answer"])
        self.assertTrue(out.work_s > 0)
        self.assertTrue(len(kinds(out, "result")) < 5)
        out = run_job(read_job(), PRESETS["board"], pop, FakeModel(), should_stop=lambda: True)
        self.assertEqual((out.status, out.calls, out.wait_s), ("stopped", 0, 0.0))

    def test_the_model_fails(self):
        def broken(model, messages, max_tokens, seed, temperature):
            if prompts.read_back(messages)[0] == "merge_read":
                raise RuntimeError("HTTP 500 from the model server")
            return fake_reply(messages)
        pop = ph.default_population()
        out = run_job(read_job(), PRESETS["fast"], pop, FakeModel(broken))
        self.check_board(out, pop)
        self.assertEqual((out.status, out.answer), ("failed", None))
        self.assertIn("HTTP 500 from the model server", out.entries[-1].body["error"])

    def test_other_errors_are_not_swallowed(self):
        def owner(q):
            raise KeyError("the owner's page broke")
        c = rules(assign="deal", copies=2, check="majority", dispute="ask_owner")
        with self.assertRaises(KeyError):
            run_job(read_job([BUDGET]), c, even_phones(2), scripted({"extract": found_by("a")}),
                    ask_owner=owner)

    def test_on_entry_sees_every_entry_in_order(self):
        seen = []
        out = run_job(read_job(), PRESETS["board"], ph.default_population(), FakeModel(),
                      on_entry=seen.append)
        self.assertEqual(seen, out.entries)
        self.assertTrue(all(a is b for a, b in zip(seen, out.entries)))


if __name__ == "__main__":
    unittest.main()
