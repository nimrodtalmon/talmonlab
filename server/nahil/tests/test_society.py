"""Tests of a season of questions: the ledger, the governance rules and the attitudes."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nahil import phones as ph                                    # noqa: E402
from nahil import society as so                                   # noqa: E402
from nahil.constitution import PRESETS                            # noqa: E402
from nahil.engine import run_job                                  # noqa: E402
from nahil.model import FakeModel, fake_reply                     # noqa: E402
from nahil.types import Doc, Job, Reply                           # noqa: E402

DOCS = [Doc("d%d" % i, "Note %d" % i, "The budget of year %d is %d NIS. " % (i, 100 + i) * 40)
        for i in range(6)]


def model():
    return FakeModel(lambda model, messages, max_tokens, seed, temperature:
                     Reply(fake_reply(messages), 100, 10))


def tasks(n):
    return [SimpleNamespace(id="t%d" % i, job=Job("t%d" % i, "", "read", "What is the budget of year 3?", DOCS))
            for i in range(n)]


def season(n, attitudes, governance, classes=None, rule="fast"):
    phones = ph.population(classes or ph.DEFAULT_CLASSES)
    return so.run_season(tasks(n), phones, attitudes, governance, PRESETS[rule], model(), run_job)


class LedgerTest(unittest.TestCase):
    def test_work_by_sums_to_work(self):
        out = run_job(tasks(1)[0].job, PRESETS["fast"], ph.default_population(), model())
        self.assertAlmostEqual(sum(out.work_by.values()), out.work_s, places=4)
        self.assertGreater(len(out.work_by), 1)

    def test_altruists_open(self):
        r = season(12, {}, so.Governance("open"))
        led = r["ledger"]
        self.assertTrue(all(a.asked == 2 and a.served == 2 for a in led.values()))
        self.assertTrue(all(a.called == 10 and a.came == 10 for a in led.values()))
        # What was given is what was received, and all work is on the books.
        self.assertAlmostEqual(sum(a.given_s for a in led.values()), sum(a.received_s for a in led.values()), places=3)
        total = sum(x["work_s"] for x in r["rounds"])
        self.assertAlmostEqual(sum(a.given_s + a.own_s for a in led.values()), total, places=2)
        self.assertTrue(all(len(x["came"]) == 5 and x["entitled"] for x in r["rounds"]))

    def test_same_job_as_the_tournament(self):
        # With everybody coming, round i is the tournament's job i (same phones, same seed).
        r = season(3, {}, so.Governance("open"))
        t = tasks(3)[2]
        import dataclasses
        out = run_job(dataclasses.replace(t.job, owner="m3"), PRESETS["fast"], ph.default_population(), model(), seed=2)
        self.assertEqual(r["rounds"][2]["wait_s"], out.wait_s)
        self.assertEqual(r["rounds"][2]["answer"], out.answer)


class AttitudeTest(unittest.TestCase):
    def test_selfish_open_never_comes_and_is_still_served(self):
        r = season(12, {"m3": "selfish"}, so.Governance("open"))
        a = r["ledger"]["m3"]
        self.assertEqual((a.called, a.came, a.given_s), (10, 0, 0.0))
        self.assertEqual(a.served, 2)
        self.assertGreater(a.received_s, 0)

    def test_all_selfish_open_is_everyone_alone(self):
        r = season(6, dict(("m%d" % i, "selfish") for i in range(1, 7)), so.Governance("open"))
        self.assertTrue(all(x["came"] == [] for x in r["rounds"]))
        self.assertTrue(all(a.served == 0 and a.received_s == 0 for a in r["ledger"].values()))
        self.assertTrue(all(list(x["work_by"]) == [x["asker"]] for x in r["rounds"]))

    def test_cooperative_stops_helping_the_one_who_stays_away(self):
        att = dict(("m%d" % i, "cooperative") for i in range(1, 7))
        att["m3"] = "selfish"
        r = season(18, att, so.Governance("open"))
        m3_rounds = [x for x in r["rounds"] if x["asker"] == "m3"]
        # Her first question comes after she was called twice and stayed away twice.
        self.assertTrue(all(x["came"] == [] for x in m3_rounds))
        others = [x for x in r["rounds"] if x["asker"] != "m3"]
        self.assertTrue(all(len(x["came"]) == 4 and "m3" not in x["came"] for x in others))

    def test_cooperatives_among_themselves_always_come(self):
        r = season(12, dict(("m%d" % i, "cooperative") for i in range(1, 7)), so.Governance("open"))
        self.assertTrue(all(len(x["came"]) == 5 for x in r["rounds"]))


class GovernanceTest(unittest.TestCase):
    def test_duty_makes_the_selfish_come_just_enough(self):
        r = season(24, {"m3": "selfish"}, so.Governance("duty", kind="duty", share=0.5))
        a = r["ledger"]["m3"]
        self.assertEqual(a.served, a.asked)
        self.assertGreaterEqual(2 * a.came, a.called)
        self.assertLess(a.came, a.called)

    def test_duty_shuts_out_the_one_who_never_comes(self):
        self.assertFalse(so.entitled(so.Account(called=4, came=1), so.Governance("d", kind="duty", share=0.5)))
        self.assertTrue(so.entitled(so.Account(called=4, came=2), so.Governance("d", kind="duty", share=0.5)))
        self.assertTrue(so.entitled(so.Account(), so.Governance("d", kind="duty", share=0.5)))

    def test_credit(self):
        g = so.Governance("c", kind="credit", allowance_s=30.0)
        self.assertTrue(so.entitled(so.Account(received_s=50, given_s=20), g))
        self.assertFalse(so.entitled(so.Account(received_s=51, given_s=20), g))
        # A selfish member comes when her next question is at risk.
        self.assertFalse(so.comes("selfish", so.Account(received_s=10, given_s=0), so.Account(), g, 15.0))
        self.assertTrue(so.comes("selfish", so.Account(received_s=20, given_s=0), so.Account(), g, 15.0))

    def test_credit_shuts_out_a_phone_that_is_not_given_work(self):
        # Under a rule where weak phones do not read, a weak phone cannot earn.
        r = season(36, {}, so.Governance("c", kind="credit", allowance_s=1.0), rule="roles")
        weak = [r["ledger"][m] for m in ("m1", "m5")]
        self.assertTrue(all(a.given_s == 0 for a in weak))
        self.assertTrue(all(a.served < a.asked for a in weak))

    def test_unknown(self):
        with self.assertRaises(ValueError):
            season(1, {}, so.Governance("x", kind="lottery"))
        with self.assertRaises(ValueError):
            season(1, {"m1": "saint"}, so.Governance("open"))


if __name__ == "__main__":
    unittest.main()


class ReadersMaxTest(unittest.TestCase):
    """The option that keeps the strong phones from reading (they plan and merge only)."""

    def rule(self, **kw):
        from nahil.constitution import from_dict
        d = {"name": "x", "assign": "claim", "copies": 1, "check": "none", "lead": "strongest", "readers": 2}
        d.update(kw)
        return from_dict(d)

    def test_strong_does_not_read(self):
        phones = ph.default_population()
        out = run_job(tasks(1)[0].job, self.rule(readers_max=2), phones, model())
        reads = [e for e in out.entries if e.kind == "result"]
        strength = dict((p.id, p.strength) for p in phones)
        self.assertTrue(reads and all(strength[e.phone] == 2 for e in reads))
        self.assertEqual(out.status, "done")
        base = run_job(tasks(1)[0].job, self.rule(), phones, model())
        self.assertTrue(any(strength[e.phone] == 3 for e in base.entries if e.kind == "result"))
        self.assertLess(out.work_by["p3"], base.work_by["p3"])

    def test_falls_back_when_no_phone_is_in_the_range(self):
        phones = ph.population(["weak", "strong"])
        out = run_job(tasks(1)[0].job, self.rule(readers_max=2), phones, model())
        self.assertEqual(out.status, "done")
        self.assertTrue(all(e.phone == "p2" for e in out.entries if e.kind == "result"))

    def test_validate(self):
        with self.assertRaises(ValueError):
            self.rule(readers_max=1)
        self.assertEqual(self.rule(readers_max=0).readers_max, 0)


class AuditTest(unittest.TestCase):
    def entry(self, ref, phone, found):
        return SimpleNamespace(kind="result", ref=ref, phone=phone, body={"copy": 0, "found": found, "text": ""})

    def test_reading_pairs(self):
        es = [self.entry("a", "p1", True), self.entry("a", "p2", False), self.entry("b", "p1", False),
              self.entry("c", "p2", True), self.entry("c", "p2", True), SimpleNamespace(kind="claim", ref="a", phone="p3", body={})]
        self.assertEqual(so.reading_pairs(es), [("p1", True, False), ("p2", False, True)])

    def test_fails_audit(self):
        g = so.Governance("a", kind="audit")
        self.assertFalse(so.fails_audit(so.Account(paired=9, missed=9), g))
        self.assertTrue(so.fails_audit(so.Account(paired=10, missed=9), g))
        self.assertFalse(so.fails_audit(so.Account(paired=10, missed=8), g))

    def test_a_lazy_phone_is_set_aside_and_no_longer_called(self):
        # A run_job stand-in: p2 always reports nothing where p4 finds something.
        from nahil.types import Outcome
        calls = []

        def fake_run(job, constitution, phones, model, **kw):
            calls.append([p.id for p in phones])
            es = []
            if any(p.id == "p2" for p in phones) and any(p.id == "p4" for p in phones):
                es = [self.entry("x%d" % i, pid, f) for i in range(4) for pid, f in (("p2", False), ("p4", True))]
            return Outcome(job_id=job.id, answer="42", full_answer="42", human_questions=0, status="done", wait_s=1.0, work_s=float(len(phones)),
                           wasted_s=0.0, calls=1, entries=es, work_by=dict((p.id, 1.0) for p in phones))

        r = so.run_season(tasks(12), ph.default_population(), {}, so.Governance("a", kind="audit"),
                          PRESETS["fast"], model(), fake_run)
        led = r["ledger"]
        # Her own question (the second job) is not counted: 12 passages after the fourth job.
        self.assertEqual(led["m2"].set_aside, 4)
        self.assertEqual(led["m4"].set_aside, 0)
        self.assertTrue(all("p2" not in c for c in calls[4:] if len(c) > 1))
        late = [x for x in r["rounds"] if x["asker"] == "m2" and x["index"] >= 4]
        self.assertTrue(late and all(not x["entitled"] for x in late))
        self.assertEqual(led["m4"].paired, 0)               # p4's partner never found anything


class MergeCheckTest(unittest.TestCase):
    """A second phone writes the final answer too; a third settles a difference."""

    def rule(self, **kw):
        from nahil.constitution import from_dict
        d = {"name": "x", "assign": "claim", "copies": 1, "check": "none", "lead": "strongest", "readers": 2}
        d.update(kw)
        return from_dict(d)

    def by_model(self, answers):
        from nahil.engine import MAX_TOKENS

        def f(model, messages, max_tokens, seed, temperature):
            if max_tokens == MAX_TOKENS["merge"]:
                return Reply("ANSWER: %s" % answers(model), 50, 5)
            return Reply(fake_reply(messages), 100, 10)
        return FakeModel(f)

    def merges(self, out):
        return [e for e in out.entries if e.kind == "merge"]

    def test_agreeing_second_answer(self):
        phones = ph.default_population()
        base = run_job(tasks(1)[0].job, self.rule(), phones, self.by_model(lambda m: "7"))
        out = run_job(tasks(1)[0].job, self.rule(merge_check="second"), phones, self.by_model(lambda m: "7"))
        self.assertEqual((out.answer, out.status), ("7", "done"))
        ms = self.merges(out)
        self.assertEqual(len(ms), 2)
        self.assertEqual(ms[0].phone, "p3")                     # the strong phone leads
        self.assertNotEqual(ms[1].phone, "p3")
        self.assertEqual(out.calls, base.calls + 1)
        self.assertGreater(out.wait_s, base.wait_s)

    def test_a_wrong_lead_is_outvoted(self):
        phones = ph.default_population()
        strong = phones[2].model
        out = run_job(tasks(1)[0].job, self.rule(merge_check="second"), phones,
                      self.by_model(lambda m: "1" if m == strong else "2"))
        self.assertEqual(out.answer, "2")
        ms = self.merges(out)
        self.assertEqual(len(ms), 3)
        self.assertEqual(len(set(e.phone for e in ms)), 3)
        self.assertEqual(ms[2].body["verdict"], "agrees with the second")

    def test_no_two_agree_the_leads_stands(self):
        phones = ph.default_population()
        seen = []

        def answers(m):
            seen.append(m)
            return str(len(seen))
        out = run_job(tasks(1)[0].job, self.rule(merge_check="second"), phones, self.by_model(answers))
        self.assertEqual(out.answer, "1")

    def test_one_phone(self):
        out = run_job(tasks(1)[0].job, self.rule(merge_check="second"), ph.population(["strong"]),
                      self.by_model(lambda m: "7"))
        self.assertEqual(out.answer, "7")
        self.assertEqual(len(self.merges(out)), 1)

    def test_two_phones_differ(self):
        phones = ph.population(["mid", "strong"])
        strong = phones[1].model
        out = run_job(tasks(1)[0].job, self.rule(merge_check="second"), phones,
                      self.by_model(lambda m: "1" if m == strong else "2"))
        self.assertEqual(out.answer, "1")
        self.assertEqual(len(self.merges(out)), 2)

    def test_unknown_value(self):
        with self.assertRaises(ValueError):
            self.rule(merge_check="third")
