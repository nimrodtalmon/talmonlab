"""The two options added on 28 December: who may do a piece (readers) and who may check (checkers)."""
import unittest
from dataclasses import replace

from nahil import constitution, engine, model, phones
from nahil.types import Doc, Job

DOCS = [Doc("d%d" % i, "Note %d" % i, "The hall was painted in year %d. The roof cost %d euros." % (2000 + i, 100 * i))
        for i in range(1, 9)]


def read_job(owner="m1"):
    return Job("j", owner, "read", "How much did the roof cost in note 3? Answer with a number.", list(DOCS))


class Roles(unittest.TestCase):
    def setUp(self):
        self.pop = phones.default_population()
        self.weak = set(p.id for p in self.pop if p.strength == 1)
        self.assertTrue(self.weak)

    def doers(self, outcome):
        return set(e.phone for e in outcome.entries if e.kind == "result")

    def test_readers_bar_weak_phones_under_claim_and_deal(self):
        for assign in ("claim", "deal", "deal_strength", "lot"):
            c = constitution.validate(replace(constitution.PRESETS["fast"], name="x", assign=assign, readers=2))
            o = engine.run_job(read_job(), c, self.pop, model.FakeModel(), seed=3)
            self.assertEqual(o.status, "done")
            self.assertFalse(self.doers(o) & self.weak, assign)
            everyone = engine.run_job(read_job(), replace(c, readers=1), self.pop, model.FakeModel(), seed=3)
            self.assertTrue(self.doers(everyone) & self.weak, assign)

    def test_readers_with_copies_use_only_able_phones(self):
        c = constitution.validate(replace(constitution.PRESETS["vote"], name="x", readers=3))
        o = engine.run_job(read_job(), c, self.pop, model.FakeModel(), seed=1)
        strong = set(p.id for p in self.pop if p.strength >= 3)
        self.assertEqual(o.status, "done")
        self.assertTrue(self.doers(o) <= strong)

    def test_a_phone_alone_reads_whatever_the_rule(self):
        weak_alone = [p for p in self.pop if p.strength == 1][:1]
        c = constitution.validate(replace(constitution.PRESETS["alone"], name="x", readers=3))
        o = engine.run_job(read_job(weak_alone[0].owner), c, weak_alone, model.FakeModel(), seed=1)
        self.assertEqual(o.status, "done")
        self.assertEqual(self.doers(o), set(p.id for p in weak_alone))

    def test_checkers_not_weaker(self):
        c = constitution.validate(replace(constitution.PRESETS["board"], name="x", checkers="not_weaker"))
        strength = dict((p.id, p.strength) for p in self.pop)
        for seed in range(4):
            o = engine.run_job(read_job("m%d" % (seed + 1)), c, self.pop, model.FakeModel(), seed=seed)
            self.assertEqual(o.status, "done")
            for e in o.entries:
                if e.kind == "check" and e.phone and e.body.get("of"):
                    self.assertGreaterEqual(strength[e.phone], strength[e.body["of"]])

    def test_opinion_job_with_roles(self):
        job = Job("j", "m1", "opinion", "What is 2 + 2? Answer with a number.")
        for name in ("roles", "roles2"):
            o = engine.run_job(job, constitution.PRESETS[name], self.pop, model.FakeModel(), seed=2)
            self.assertEqual(o.status, "done")
            self.assertFalse(self.doers(o) & self.weak)

    def test_validation_and_neighbours(self):
        with self.assertRaises(ValueError):
            constitution.validate(replace(constitution.PRESETS["fast"], readers=0))
        with self.assertRaises(ValueError):
            constitution.validate(replace(constitution.PRESETS["fast"], checkers="stronger"))
        names = [n.name for n in constitution.neighbours(constitution.PRESETS["board"])]
        self.assertIn("board+readers=2", names)
        self.assertIn("board+checkers=not_weaker", names)
        self.assertNotIn("fast+checkers=not_weaker", [n.name for n in constitution.neighbours(constitution.PRESETS["fast"])])
        d = constitution.describe(constitution.PRESETS["roles"])
        self.assertIn("readers", d)


if __name__ == "__main__":
    unittest.main()
