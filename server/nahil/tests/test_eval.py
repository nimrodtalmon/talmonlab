"""Tests of the generated test sets (nahil/evalset.py) and of the scoring (nahil/score.py).

Run from the project folder:  python -m unittest discover -s tests -p "test_eval*.py"
"""
import datetime
import hashlib
import itertools
import math
import os
import re
import subprocess
import sys
import unittest
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from nahil import evalset, score          # noqa: E402
from nahil.score import is_correct, normalise, wilson   # noqa: E402

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


class Gold:
    """A stand-in for a task, for scoring tests."""

    def __init__(self, gold, accept=(), reject=()):
        self.gold = gold
        self.accept = [normalise(a) for a in accept]
        self.reject = list(reject)


def fingerprint(tasks):
    h = hashlib.sha256()
    for t in tasks:
        parts = [t.id, t.kind, t.sub, t.gold, t.note, t.job.question, repr(t.accept), repr(t.reject)]
        parts += [d.id + d.title + d.text for d in t.job.docs]
        h.update("\x1f".join(parts).encode("utf-8"))
    return h.hexdigest()


class TestNormalise(unittest.TestCase):
    def test_cases(self):
        cases = {
            "The answer is 1,250 crowns.": "1250",
            "ANSWER: $4,250.00": "4250",
            "\u20ac 85": "85",
            "12 km/h": "12",
            "  \"Tuesday\"  ": "tuesday",
            "It is the Old Schoolhouse.": "old schoolhouse",
            "15th June 2024": "15 june 2024",
            "children's corner": "childrens corner",
            "Repair Caf\u00e9": "repair cafe",
            "19:30": "19:30",
            "3/8": "3/8",
            "-5": "-5",
            "007": "7",
            "": "",
            None: "",
        }
        for text, want in cases.items():
            self.assertEqual(normalise(text), want, text)

    def test_not_found(self):
        for text in ["NOT FOUND", "Not found.", "not found in the documents", "None", "none.",
                     "No answer", "unknown", "Unknown.", "N/A", "n/a", "nothing", "NOTHING",
                     "The documents do not say.", "It is not mentioned in the pile",
                     "Cannot be determined", "The answer is not found", "not stated",
                     "Not found in the 2024 budget"]:
            self.assertEqual(normalise(text), "not found", text)
        for text in ["12", "nobody found it funny at all but the answer is 7", "Nonesuch Hall",
                     "no", "found"]:
            self.assertNotEqual(normalise(text), "not found", text)

    def test_idempotent(self):
        for text in ["The answer is 1,250 crowns.", "N/A", "15th June", "7:30 p.m.", "-5", "3/8",
                     "Dalia Kelorin (treasurer)", "not found", "2024-06-15", "A the an"]:
            once = normalise(text)
            self.assertEqual(normalise(once), once, text)


class TestIsCorrect(unittest.TestCase):
    def test_numbers(self):
        gold = Gold("1250")
        for answer in ["1250", "1,250", "1,250 crowns", "$1,250", "\u20ac1250.00", "1250.0",
                       "The total is 1,250 crowns.", "about 1250 (see the 2024 budget)",
                       "1250 crowns in 2024", "**1,250**", "= 1250"]:
            self.assertTrue(is_correct(answer, gold), answer)
        for answer in ["1251", "125", "12,500", "in 2024 it was 1,250", "850, or maybe 1,250",
                       "1,250,000", "-1250", "", "   ", None, "NOT FOUND", "a lot",
                       "one thousand", "12.50", "x1250"]:
            self.assertFalse(is_correct(answer, gold), answer)

    def test_number_words_and_small_numbers(self):
        self.assertTrue(is_correct("seven", Gold("7")))
        self.assertTrue(is_correct("Twenty-five people", Gold("25")))
        self.assertTrue(is_correct("two hundred and six", Gold("206")))
        self.assertFalse(is_correct("seventy", Gold("7")))
        self.assertFalse(is_correct("3 + 4 = 7", Gold("7")))      # a wrong number comes first
        self.assertTrue(is_correct("7 (3 + 4)", Gold("7")))
        self.assertTrue(is_correct("22.1 litres", Gold("22.1")))
        self.assertFalse(is_correct("22", Gold("22.1")))
        self.assertTrue(is_correct("4.50", Gold("4.5")))

    def test_fractions(self):
        gold = Gold("3/8")
        for answer in ["3/8", "3 / 8", "6/16", "0.375", "37.5%", "The probability is 3/8."]:
            self.assertTrue(is_correct(answer, gold), answer)
        for answer in ["3", "8/3", "1/8", "38", "0.38"]:
            self.assertFalse(is_correct(answer, gold), answer)

    def test_text(self):
        gold = Gold("Dalia Kelorin", ["Dalia Kelorin"], ["Tomas Branavel", "Ines Moravel"])
        for answer in ["Dalia Kelorin", "dalia kelorin.", "It was Dalia Kelorin",
                       "Dalia Kelorin (the treasurer)", "\"Dalia Kelorin\"",
                       "The answer is Dalia Kelorin"]:
            self.assertTrue(is_correct(answer, gold), answer)
        for answer in ["Dalia", "Kelorin", "Dalia K.", "Tomas Branavel",
                       "Dalia Kelorin or Tomas Branavel", "Dalia Kelorina", None, "",
                       "NOT FOUND", "unknown",
                       "I think that after looking at all of it the answer may be Dalia Kelorin"]:
            self.assertFalse(is_correct(answer, gold), answer)

    def test_long_rambling_answer(self):
        gold = Gold("the old schoolhouse", ["the old schoolhouse"])
        self.assertTrue(is_correct("at the Old Schoolhouse", gold))
        self.assertTrue(is_correct("It takes place in the old schoolhouse.", gold))
        long = ("Well, the notice says many things, and one of them is that it will be held "
                "in the old schoolhouse, although the green was also mentioned")
        self.assertFalse(is_correct(long, gold))

    def test_weekday_time_date(self):
        day = Gold("Tuesday", ["Tuesday", "Tuesdays", "Tue"], ["Monday", "Wednesday"])
        self.assertTrue(is_correct("Tuesdays", day))
        self.assertTrue(is_correct("on a Tuesday", day))
        self.assertFalse(is_correct("Monday or Tuesday", day))
        self.assertFalse(is_correct("Thursday", day))
        clock = Gold("19:30", evalset._clock_forms("19:30"))
        for answer in ["19:30", "7:30 pm", "7:30pm", "19.30", "at 19:30"]:
            self.assertTrue(is_correct(answer, clock), answer)
        for answer in ["19:00", "9:30", "7:30", "19", "1930 crowns"]:
            self.assertFalse(is_correct(answer, clock), answer)
        self.assertFalse(is_correct("14", Gold("14:00", evalset._clock_forms("14:00"))))
        date = Gold("15 June", evalset._date_forms(datetime.date(2024, 6, 15)))
        for answer in ["15 June", "June 15", "15th June", "June 15th, 2024", "15 June 2024",
                       "Saturday 15 June 2024", "2024-06-15", "15/6", "15/06/2024", "15 Jun"]:
            self.assertTrue(is_correct(answer, date), answer)
        for answer in ["16 June", "15 July", "5 June", "June", "15"]:
            self.assertFalse(is_correct(answer, date), answer)

    def test_not_found_gold(self):
        gold = Gold("NOT FOUND")
        for answer in ["NOT FOUND", "not found", "Not found.", "None", "unknown", "N/A",
                       "The documents do not say", "no answer"]:
            self.assertTrue(is_correct(answer, gold), answer)
        for answer in ["1250", "Dalia Kelorin", "", None, "found", "the old schoolhouse",
                       "probably 12, but it is not stated clearly anywhere in these documents at all"]:
            self.assertFalse(is_correct(answer, gold), answer)

    def test_accents_do_not_matter(self):
        gold = Gold("repair caf\u00e9", ["repair caf\u00e9"])
        self.assertTrue(is_correct("the repair cafe", gold))
        self.assertTrue(is_correct("Repair Caf\u00e9", gold))

    def test_task_without_reject(self):
        class Bare:
            gold = "plant swap"
            accept = ["plant swap"]
        self.assertTrue(is_correct("the plant swap", Bare()))

    def test_wilson(self):
        low, high = wilson(5, 10)
        self.assertAlmostEqual(low, 0.2366, places=3)
        self.assertAlmostEqual(high, 0.7634, places=3)
        self.assertEqual(wilson(0, 0), (0.0, 1.0))
        low, high = wilson(0, 20)
        self.assertEqual(low, 0.0)
        self.assertTrue(0.1 < high < 0.2)
        low, high = wilson(20, 20)
        self.assertTrue(0.8 < low < 0.9 and high > 0.999)


class TestWords(unittest.TestCase):
    """The vocabulary must not create ambiguity or leak facts."""

    def test_no_phrase_inside_another(self):
        for kind in evalset._KINDS:
            for group in ("venues", "stores", "roles", "budget", "events", "activities",
                          "equipment", "fee_cats", "proposals"):
                words = kind[group]
                self.assertEqual(len(set(words)), len(words))
                for a, b in itertools.permutations(words, 2):
                    self.assertNotIn(a, b, "%s / %s" % (kind["key"], group))

    def test_filler_states_no_fact(self):
        def has(phrase, text):
            return re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(phrase), text.lower()) is not None

        for kind in evalset._KINDS:
            keys = kind["budget"] + kind["events"] + kind["activities"] + kind["equipment"] + kind["roles"]
            loose = kind["matters"] + kind["proposals"]
            for sort, pool in evalset._FILL.items():
                for sentence in pool:
                    self.assertFalse(any(ch.isdigit() for ch in sentence), sentence)
                    for key in keys + kind["fee_cats"]:
                        self.assertFalse(has(key, sentence), "%s in filler: %s" % (key, sentence))
            for phrase in loose:
                self.assertFalse(any(ch.isdigit() for ch in phrase), phrase)
                for key in keys:
                    self.assertFalse(has(key, phrase), "%s / %s" % (kind["key"], phrase))

    def test_enough_words(self):
        for kind in evalset._KINDS:
            self.assertGreaterEqual(len(kind["budget"]), 8)
            self.assertGreaterEqual(len(kind["events"]), 6)
            self.assertGreaterEqual(len(kind["activities"]), 6)
            self.assertGreaterEqual(len(kind["equipment"]), 8)
            self.assertGreaterEqual(len(kind["proposals"]), 6)
            self.assertEqual(len(kind["fee_cats"]), 3)


class TestRead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = evalset.generate_read(30, 7)
        cls.more = evalset.generate_read(20, 8) + evalset.generate_read(20, 9)

    def every(self):
        return self.tasks + self.more

    def test_deterministic(self):
        self.assertEqual(fingerprint(evalset.generate_read(30, 7)), fingerprint(self.tasks))
        self.assertNotEqual(fingerprint(evalset.generate_read(30, 6)), fingerprint(self.tasks))

    def test_same_under_another_hash_seed(self):
        code = ("import sys, hashlib; sys.path.insert(0, %r)\n"
                "from nahil import evalset\n"
                "h = hashlib.sha256()\n"
                "for t in evalset.generate_read(6, 7) + evalset.generate_opinion(10, 7):\n"
                "    parts = [t.id, t.gold, t.job.question] + [d.text for d in t.job.docs]\n"
                "    h.update('|'.join(parts).encode('utf-8'))\n"
                "print(h.hexdigest())\n") % ROOT
        seen = set()
        for hash_seed in ("1", "2", "33"):
            env = dict(os.environ)
            env["PYTHONHASHSEED"] = hash_seed
            out = subprocess.run([sys.executable, "-c", code], env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, universal_newlines=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            seen.add(out.stdout.strip())
        self.assertEqual(len(seen), 1)

    def test_counts_and_mix(self):
        self.assertEqual(len(self.tasks), 30)
        subs = [t.sub for t in self.tasks]
        self.assertEqual(subs.count("needle"), 12)
        self.assertEqual(subs.count("multi"), 12)
        self.assertEqual(subs.count("absent"), 6)
        self.assertEqual(len({t.id for t in self.tasks}), 30)
        for n in (0, 1, 2, 3, 5, 10):
            tasks = evalset.generate_read(n, 3)
            self.assertEqual(len(tasks), n)
            if n == 10:
                self.assertEqual(sorted(t.sub for t in tasks).count("absent"), 2)
                self.assertEqual(sorted(t.sub for t in tasks).count("multi"), 4)
        for t in self.every():
            self.assertEqual(t.kind, "read")
            self.assertEqual(t.job.kind, "read")
            self.assertEqual(t.job.id, t.id)
            self.assertEqual(t.job.owner, "")
            self.assertNotIn("NOT FOUND", t.job.question)
            self.assertIn("Answer", t.job.question)
            self.assertTrue(t.note)

    def test_many_recipes_are_used(self):
        recipes = {t.meta["recipe"] for t in self.every()}
        self.assertGreaterEqual(len(recipes), 25)

    def test_documents(self):
        for t in self.every():
            self.assertEqual(len(t.job.docs), 16)
            self.assertEqual(len({d.id for d in t.job.docs}), 16)
            self.assertEqual(len({d.text for d in t.job.docs}), 16)
            for d in t.job.docs:
                words = len(d.text.split())
                self.assertTrue(150 <= words <= 350, "%s %s: %d words" % (t.id, d.id, words))
                self.assertTrue(d.text.startswith(d.title))

    def test_docs_per_pile(self):
        for size in (8, 12, 24):
            for t in evalset.generate_read(5, 4, docs_per_pile=size):
                self.assertEqual(len(t.job.docs), size)
                self.assertEqual(evalset.verify(t), [])
        with self.assertRaises(ValueError):
            evalset.generate_read(1, 1, docs_per_pile=3)

    def test_piles_differ(self):
        tasks = self.every()
        for group in (self.tasks, self.more[:20], self.more[20:]):
            names = [t.meta["community"] for t in group]
            self.assertEqual(len(set(names)), len(names))
        texts = [d.text for t in tasks for d in t.job.docs]
        self.assertEqual(len(set(texts)), len(texts))
        kinds = {t.job.docs[0].title.split(":")[0].split()[-1] for t in tasks}
        self.assertGreaterEqual(len(kinds), 5)
        # Two piles share little wording: compare their sets of sentences.
        def sentences(task):
            out = set()
            for d in task.job.docs:
                out.update(s.strip() for s in re.split(r"[.\n]", d.text) if len(s.split()) > 3)
            return out
        for a, b in zip(tasks, tasks[1:]):
            sa, sb = sentences(a), sentences(b)
            self.assertLess(len(sa & sb) / float(len(sa | sb)), 0.6)

    def test_verify_finds_nothing(self):
        for t in self.every():
            self.assertEqual(evalset.verify(t), [], t.id)

    def test_verify_catches_a_wrong_gold(self):
        import copy
        t = copy.deepcopy([x for x in self.tasks if x.sub == "needle"][0])
        t.gold = "123456789"
        self.assertTrue(evalset.verify(t))

    def test_ledger_is_the_whole_truth(self):
        """Every fact sentence is in its document, and no other sentence states a fact."""
        for t in self.every():
            texts = {d.id: d.text for d in t.job.docs}
            rest = dict(texts)
            for e in t.meta["ledger"]:
                self.assertIn(e["text"], texts[e["doc"]])
                rest[e["doc"]] = rest[e["doc"]].replace(e["text"], " ")
            surnames = [p.split()[1] for p in t.meta["lists"]["people"]]
            for doc_id, left in rest.items():
                self.assertIsNone(re.search(r"\d", left), "%s %s: %s" % (t.id, doc_id, left))
                for s in surnames:
                    self.assertNotIn(s, left)

    def find(self, task, ref):
        return [e for e in task.meta["ledger"]
                if e["type"] == ref["type"] and e["key"] == ref["key"] and e["attr"] == ref["attr"]]

    def test_needles_recomputed(self):
        seen = 0
        for t in self.every():
            if t.sub != "needle":
                continue
            seen += 1
            args = t.meta["args"]
            found = self.find(t, args["ref"])
            self.assertEqual(len(found), 1, t.id)
            e = found[0]
            doc = [d for d in t.job.docs if d.id == e["doc"]][0]
            self.assertIn(e["text"], doc.text)
            form = args["form"]
            if form in ("number", "money"):
                self.assertEqual(t.gold, str(e["value"]))
                self.assertIn("{:,}".format(e["value"]), e["text"])
            elif form == "date":
                d = datetime.date.fromisoformat(e["value"])
                self.assertEqual(t.gold, "%d %s" % (d.day, MONTHS[d.month - 1]))
                self.assertIn("%s %d %s %d" % (DAYS[d.weekday()], d.day, MONTHS[d.month - 1], d.year), e["text"])
            else:
                self.assertEqual(t.gold, e["value"])
                self.assertIn(t.gold, e["text"])
            self.assertTrue(is_correct(t.gold, t))
            self.assertIn(e["doc"], t.note)
        self.assertGreater(seen, 20)

    def test_needles_have_distractors(self):
        """Another fact of the same sort but about another year or item is in the pile."""
        with_distractor = 0
        needles = [t for t in self.every() if t.sub == "needle"]
        for t in needles:
            ref = t.meta["args"]["ref"]
            same_sort = [e for e in t.meta["ledger"]
                         if e["type"] == ref["type"] and e["attr"] == ref["attr"] and e["key"] != ref["key"]]
            if same_sort:
                with_distractor += 1
        self.assertEqual(with_distractor, len(needles))

    def test_multi_recomputed(self):
        seen = set()
        for t in self.every():
            if t.sub != "multi":
                continue
            args = t.meta["args"]
            how = t.meta["compute"]
            seen.add(how)
            self.assertGreaterEqual(len(t.meta["used_docs"]), 2, t.id)
            if how in ("sum", "diff", "earlier"):
                entries = [self.find(t, ref) for ref in args["refs"]]
                self.assertTrue(all(len(x) == 1 for x in entries))
                values = [x[0]["value"] for x in entries]
                self.assertGreaterEqual(len({x[0]["doc"] for x in entries}), 2)
                if how == "sum":
                    self.assertEqual(t.gold, str(sum(values)))
                elif how == "diff":
                    self.assertEqual(t.gold, str(abs(values[0] - values[1])))
                    self.assertNotEqual(values[0], values[1])
                    if " more " in t.job.question and "How many more people" in t.job.question:
                        # "more people came to the A than to the B": A is the larger one.
                        year = int(re.search(r"came to the (\d{4})", t.job.question).group(1))
                        by_year = {x[0]["key"][1]: x[0]["value"] for x in entries}
                        self.assertEqual(by_year[year], max(values))
                else:
                    first = min(entries, key=lambda x: x[0]["value"])[0]
                    self.assertEqual(t.gold, first["key"][0])
            elif how == "count_place":
                places = [e for e in t.meta["ledger"] if e["type"] == "event" and e["attr"] == "place"
                          and e["key"][1] == args["year"]]
                here = [e for e in places if e["value"] == args["place"]]
                self.assertEqual(t.gold, str(len(here)))
                self.assertGreaterEqual(len(here), 2)
                self.assertGreater(len(places), len(here))
                self.assertEqual(len({e["doc"] for e in here}), len(here))
            elif how == "role_event":
                who = self.find(t, args["role"])[0]["value"]
                events = [e for e in t.meta["ledger"] if e["type"] == "event" and e["attr"] == "organiser"
                          and e["value"] == who and e["key"][1] == args["role"]["key"][1]]
                self.assertEqual([e["key"][0] for e in events], [t.gold])
            elif how == "role_weekday":
                who = self.find(t, args["role"])[0]["value"]
                led = [e for e in t.meta["ledger"] if e["type"] == "sched" and e["attr"] == "leader"
                       and e["value"] == who and e["key"][1] == args["season"]]
                self.assertEqual(len(led), 1)
                self.assertIn(t.gold, led[0]["text"])
            elif how == "moved":
                days = {}
                for e in t.meta["ledger"]:
                    if e["type"] == "sched" and e["attr"] == "weekday":
                        days.setdefault(e["key"][0], {})[e["key"][1]] = e["value"]
                moved = [a for a, d in days.items() if len(d) == 2 and len(set(d.values())) == 2]
                self.assertEqual(moved, [t.gold])
            self.assertTrue(is_correct(t.gold, t))
        self.assertGreaterEqual(len(seen), 6)

    def test_inventory_question_direction(self):
        for t in self.every():
            if t.meta["recipe"] != "_m_inventory":
                continue
            a, b = [self.find(t, ref)[0] for ref in t.meta["args"]["refs"]]   # earlier, later
            self.assertIn("more" if b["value"] > a["value"] else "fewer", t.job.question)

    def test_absent_piles_lack_the_answer(self):
        seen = 0
        for t in self.every():
            if t.sub != "absent":
                self.assertNotEqual(t.gold, "NOT FOUND")
                continue
            seen += 1
            self.assertEqual(t.gold, "NOT FOUND")
            args = t.meta["args"]
            # No sentence of the pile states the asked fact ...
            self.assertEqual(self.find(t, args["ref"]), [], t.id)
            # ... the document that would hold it does not mention its subject ...
            for d in t.job.docs:
                if t.meta["homes"][d.id] in args["homes"]:
                    self.assertNotIn(args["term"].lower(), d.text.lower(), t.id)
            # ... and the pile does hold near misses.
            near = [e for ref in args["near"] for e in self.find(t, ref)]
            self.assertTrue(near, t.id)
            for e in near:
                self.assertNotEqual((e["key"], e["attr"]), (args["ref"]["key"], args["ref"]["attr"]))
            self.assertTrue(is_correct("NOT FOUND", t))
            self.assertFalse(is_correct(str(near[0]["value"]), t))
        self.assertGreaterEqual(seen, 12)

    def test_wrong_candidates_are_rejected(self):
        for t in self.every():
            for wrong in t.reject[:3]:
                self.assertFalse(is_correct(wrong, t))
                self.assertFalse(is_correct("%s or %s" % (t.gold, wrong), t))

    def test_show(self):
        text = evalset.show(self.tasks[0], docs=2)
        self.assertIn(self.tasks[0].job.question, text)
        self.assertEqual(text.count("--- d"), 2)


class TestOpinion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = evalset.generate_opinion(60, 7) + evalset.generate_opinion(60, 8)

    def test_deterministic(self):
        self.assertEqual(fingerprint(evalset.generate_opinion(60, 7)), fingerprint(self.tasks[:60]))
        self.assertNotEqual(fingerprint(evalset.generate_opinion(60, 5)), fingerprint(self.tasks[:60]))

    def test_counts_and_mix(self):
        for n in (0, 1, 4, 5, 20):
            self.assertEqual(len(evalset.generate_opinion(n, 2)), n)
        first = self.tasks[:60]
        subs = [t.sub for t in first]
        for sub in ("arithmetic", "dates", "ordering", "rates", "chance"):
            self.assertEqual(subs.count(sub), 12)
            levels = [t.meta["level"] for t in first if t.sub == sub]
            self.assertEqual(sorted(set(levels)), [1, 2, 3])
        self.assertEqual(len({t.job.question for t in first}), 60)
        for t in self.tasks:
            self.assertEqual(t.kind, "opinion")
            self.assertEqual(t.job.kind, "opinion")
            self.assertEqual(t.job.docs, [])
            self.assertIn("Answer", t.job.question)      # the form of the answer is stated
            self.assertEqual(evalset.verify(t), [])
            self.assertTrue(is_correct(t.gold, t))
            self.assertFalse(is_correct("NOT FOUND", t))

    def test_arithmetic_and_rates_recomputed(self):
        seen = 0
        for t in self.tasks:
            if t.sub not in ("arithmetic", "rates"):
                continue
            seen += 1
            expr = t.meta["expr"]
            self.assertRegex(expr, r"^[0-9+\-*/%() ]+$")
            if "//" in expr or "%" in expr:
                value = Fraction(eval(expr, {"__builtins__": {}}))      # whole numbers only
            else:
                value = eval(re.sub(r"(\d+)", r"Fraction(\1)", expr), {"Fraction": Fraction})
            self.assertEqual(Fraction(t.gold), value, t.id)
            self.assertGreater(value, 0)
            if t.sub == "arithmetic":
                self.assertEqual(value.denominator, 1)
                steps = len(re.findall(r"//|[+\-*/%]", expr))
                self.assertTrue(2 <= steps <= 5, expr)
            # The numbers of the calculation are stated in the question.
            for number in re.findall(r"\d+", expr):
                if number not in ("60", "1000", "3600", "100", "10", "1", "4", "3"):
                    tenth = "%s\\.%s" % (number[:-1], number[-1])      # 75 / 10 is written 7.5
                    whole = number[:-1] if number.endswith("0") else number
                    self.assertRegex(t.job.question,
                                     r"(?<![\d.])(%s|%s|%s)(?![\d.]\d)" % (number, tenth, whole))
        self.assertGreater(seen, 30)

    def test_dates_recomputed(self):
        seen = 0
        for t in self.tasks:
            if t.sub != "dates":
                continue
            seen += 1
            m = t.meta
            if m["want"] == "end":
                total = m["start"] + m["other"]
                self.assertEqual(t.gold, "%02d:%02d" % (total // 60, total % 60))
                self.assertLess(total, 24 * 60)
            elif m["want"] == "span":
                self.assertEqual(int(t.gold), 24 * 60 - m["start"] + m["other"])
            else:
                d1 = datetime.date.fromisoformat(m["d1"])
                d2 = datetime.date.fromisoformat(m["d2"])
                if m["want"] == "weekday":
                    self.assertEqual(t.gold, DAYS[d2.weekday()])
                    self.assertIn(DAYS[d1.weekday()], t.job.question)
                elif m["want"] == "days":
                    self.assertEqual(int(t.gold), (d2 - d1).days)
                else:
                    self.assertEqual(t.gold, "%d %s" % (d2.day, MONTHS[d2.month - 1]))
                    days = re.search(r"date (\d+) days (after|before)", t.job.question)
                    if days:
                        step = int(days.group(1)) * (1 if days.group(2) == "after" else -1)
                        self.assertEqual(d1 + datetime.timedelta(days=step), d2)
                    else:
                        self.assertEqual(d1 + datetime.timedelta(days=7 * (m["sessions"] - 1)), d2)
        self.assertGreater(seen, 15)

    def test_ordering_puzzles_have_one_solution(self):
        def fits(order, clues):
            pos = {name: i for i, name in enumerate(order)}
            for clue in clues:
                a = pos[clue[1]]
                b = pos[clue[2]] if len(clue) > 2 else None
                ok = {"before": lambda: a < b, "next": lambda: b - a == 1,
                      "notfirst": lambda: a != 0, "notlast": lambda: a != len(order) - 1,
                      "apart": lambda: abs(a - b) == 2}[clue[0]]()
                if not ok:
                    return False
            return True

        seen = 0
        for t in self.tasks:
            if t.sub != "ordering":
                continue
            seen += 1
            m = t.meta
            self.assertEqual(len(m["items"]), m["level"] + 2)
            solutions = [list(p) for p in itertools.permutations(m["items"]) if fits(p, m["clues"])]
            self.assertEqual(len(solutions), 1, t.id)
            self.assertEqual(solutions[0], m["order"])
            self.assertEqual(t.gold, solutions[0][m["ask"]])
            # No clue is redundant, and every name and clue is in the question.
            for i in range(len(m["clues"])):
                rest = m["clues"][:i] + m["clues"][i + 1:]
                more = [p for p in itertools.permutations(m["items"]) if fits(p, rest)]
                self.assertGreater(len(more), 1)
            for name in m["items"]:
                self.assertIn(name, t.job.question)
            self.assertEqual(sorted(t.reject + [t.gold]), sorted(m["items"]))
            for wrong in t.reject:
                self.assertFalse(is_correct(wrong, t))
        self.assertGreater(seen, 15)

    def test_chance_recomputed(self):
        seen = 0
        for t in self.tasks:
            if t.sub != "chance":
                continue
            seen += 1
            s = t.meta["spec"]
            kind = s["type"]
            if kind == "bag1":
                want = Fraction(s["red"], s["red"] + s["blue"])
            elif kind == "bag2":
                n = s["red"] + s["blue"]
                want = Fraction(s["red"] * (s["red"] - 1), n * (n - 1))
            elif kind == "die_over":
                want = Fraction(6 - s["k"], 6)
            elif kind == "dice_sum":
                want = Fraction(6 - abs(7 - s["sum"]), 36)
            elif kind == "coins":
                want = Fraction(math.comb(s["n"], s["k"]), 2 ** s["n"])
            elif kind == "row":
                want = Fraction(math.factorial(s["n"]))
            elif kind == "choose":
                want = Fraction(math.comb(s["n"], s["k"]))
            elif kind == "officers":
                want = Fraction(s["n"] * (s["n"] - 1))
            else:
                want = Fraction(s["a"] * s["b"] * s["c"])
            self.assertEqual(Fraction(t.gold), want, t.id)
            if want.denominator != 1:
                self.assertEqual(t.gold, "%d/%d" % (want.numerator, want.denominator))
                self.assertIn("fraction in lowest terms", t.job.question)
                self.assertNotIn("example %s." % t.gold, t.job.question)
        self.assertGreater(seen, 15)

    def test_calc(self):
        self.assertEqual(evalset.calc("(32 + 29) % 5"), 1)
        self.assertEqual(evalset.calc("1 / (1 / 10 + 1 / 15)"), 6)
        self.assertEqual(evalset.calc("65 / 10 * 340 / 100"), Fraction(221, 10))
        with self.assertRaises(ValueError):
            evalset.calc("__import__('os')")


if __name__ == "__main__":
    unittest.main()
