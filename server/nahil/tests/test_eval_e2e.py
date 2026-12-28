"""End to end: the generated test sets through the real engine with the core's FakeModel.

Skipped when the core modules are not there. The fake model is not clever, so these tests
check that the parts fit together, not that the answers are right.
"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from nahil import evalset, tournament          # noqa: E402

try:
    from nahil import constitution, engine, phones
    from nahil.model import FakeModel
    CORE = True
except ImportError:
    CORE = False


@unittest.skipUnless(CORE, "the core modules are not installed")
class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = evalset.generate_read(5, 1, docs_per_pile=8) + evalset.generate_opinion(5, 1)
        cls.phones = phones.default_population()
        presets = constitution.PRESETS
        if not isinstance(presets, dict):
            presets = {c.name: c for c in presets}
        cls.presets = presets
        cls.cons = [presets[n] for n in sorted(presets) if n != "alone"][:3]

    def play(self, **kw):
        return tournament.run(self.cons, self.tasks, self.phones, FakeModel(), engine.run_job,
                              seed=1, alone=self.presets.get("alone"), **kw)

    def test_tournament(self):
        results = self.play()
        json.dumps(results)
        names = [r["name"] for r in results["rows"]]
        for c in self.cons:
            self.assertIn(c.name, names)
            self.assertIn("alone@" + c.name, names)
        self.assertIn("alone", names)
        for row in results["rows"]:
            self.assertEqual(row["n"], 10)
            self.assertTrue(0.0 <= row["accuracy"] <= 1.0)
            self.assertGreater(row["mean_work_s"], 0.0)
            self.assertGreater(row["calls_per_job"], 0.0)
            self.assertTrue(0.0 <= row["wasted_fraction"] <= 1.0)
            self.assertEqual(set(row["statuses"]) - {"done", "deadline", "failed"}, set())
        owners = {p.owner for p in self.phones}
        for r in results["tasks"]:
            self.assertIn(r["owner"], owners)
            self.assertIn(r["status"], ("done", "deadline", "failed"))
            if r["row"].startswith("alone@") and not r.get("reused"):
                # The lone phone stops at the swarm's waiting time (plus its last call).
                self.assertGreater(r["deadline_s"], 0.0)
        # The lone phone works alone: its work is its waiting time or less.
        alone = [r for r in results["tasks"] if r["row"] == "alone"]
        for r in alone:
            self.assertLessEqual(r["work_s"], r["wait_s"] + 1e-6)
        # Several phones answer a read job sooner than one phone.
        rows = {r["name"]: r for r in results["rows"]}
        self.assertLess(rows[self.cons[0].name]["mean_wait_s"], rows["alone"]["mean_wait_s"])
        self.assertTrue(tournament.format_table(results))

    def test_deterministic_and_resumable(self):
        first = self.play()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "r.json")
            count = [0]

            def stop():
                count[0] += 1
                return count[0] > 400            # polled between and inside jobs

            part = self.play(out_path=path, should_stop=stop, save_every_s=0)
            self.assertTrue(part["meta"]["stopped"])
            self.assertLess(len(part["tasks"]), len(first["tasks"]))
            whole = self.play(out_path=path)
            self.assertFalse(whole["meta"]["stopped"])
            self.assertEqual(whole["tasks"], first["tasks"])
            self.assertEqual(whole["rows"], first["rows"])

    def test_evolve(self):
        start = self.presets.get("board", self.cons[0])
        results = tournament.evolve(start, self.tasks[:6], self.phones, FakeModel(),
                                    engine.run_job, constitution.neighbours, rounds=1)
        ev = results["evolve"]
        self.assertGreater(len(ev["tried"]), 3)
        self.assertEqual(ev["trajectory"][0]["name"], start.name)
        self.assertEqual(len(results["rows"]), len(ev["tried"]))
        for e in ev["tried"][1:]:
            self.assertTrue(e["changed"])
            constitution.validate(constitution.from_dict(e["constitution"]))

    def test_evolve_side_by_side_and_more_phones(self):
        # the search with several tasks at once gives the same rows as one at a time,
        # and a tournament runs with a list of phones of its own (12 here)
        start = self.presets.get("roles", self.cons[0])
        one = tournament.evolve(start, self.tasks[:6], self.phones, FakeModel(),
                                engine.run_job, constitution.neighbours, rounds=1)
        six = tournament.evolve(start, self.tasks[:6], self.phones, FakeModel(),
                                engine.run_job, constitution.neighbours, rounds=1, workers=6)
        self.assertEqual([(r["name"], r["correct"]) for r in one["rows"]],
                         [(r["name"], r["correct"]) for r in six["rows"]])
        from nahil import phones as phones_mod
        twelve = phones_mod.population(phones_mod.DEFAULT_CLASSES * 2)
        res = tournament.run([start], self.tasks[:4], twelve, FakeModel(), engine.run_job, workers=2)
        self.assertEqual(len(res["meta"]["phones"]), 12)
        self.assertEqual(res["rows"][0]["n"], 4)

    def test_archive_tasks(self):
        # a pile shared by four communities: four times the documents, the same gold answers,
        # the community named in the question, the same pile every time, and it runs
        from nahil import evalset
        plain = evalset.generate_read(5, 9)
        big = evalset.generate_read_archive(5, 9, communities=4)
        again = evalset.generate_read_archive(5, 9, communities=4)
        self.assertEqual([t.gold for t in plain], [t.gold for t in big])
        for p, b, a in zip(plain, big, again):
            self.assertEqual(len(b.job.docs), 4 * len(p.job.docs))
            self.assertEqual(len(set(d.id for d in b.job.docs)), len(b.job.docs))
            self.assertTrue(b.job.question.startswith("About the %s: " % p.meta["community"]))
            self.assertEqual(len(set(b.meta["communities"])), 4)
            self.assertEqual([d.id for d in b.job.docs], [d.id for d in a.job.docs])
            self.assertEqual(evalset.verify(b), [])
        with self.assertRaises(ValueError):
            evalset.generate_read_archive(2, 9, communities=0)
        res = tournament.run([self.presets["roles"]], big[:2], self.phones, FakeModel(),
                             engine.run_job, extra={"setup": {"communities": 4}})
        self.assertEqual(res["setup"]["communities"], 4)
        self.assertEqual(res["rows"][0]["n"], 2)


if __name__ == "__main__":
    unittest.main()
