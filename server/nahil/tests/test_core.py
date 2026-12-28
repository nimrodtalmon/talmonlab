"""Tests of the parts around the engine: constitutions, phones, prompts, jobs, models."""
import json
import os
import random
import sys
import tempfile
import threading
import unittest
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nahil import constitution, jobs, phones, prompts                     # noqa: E402
from nahil.model import CachedModel, FakeModel, HttpModel, count_tokens   # noqa: E402
from nahil.types import Constitution, Doc, Reply                          # noqa: E402


class ConstitutionTest(unittest.TestCase):
    def test_presets_are_valid_and_distinct(self):
        names = ["alone", "fast", "board", "foreman", "pairs", "vote", "careful"]
        for name in names:
            self.assertIn(name, constitution.PRESETS)
        points = set()
        for name, c in constitution.PRESETS.items():
            self.assertEqual(c.name, name)
            constitution.validate(c)
            d = constitution.to_dict(c)
            del d["name"]
            points.add(json.dumps(d, sort_keys=True))
        self.assertEqual(len(points), len(constitution.PRESETS))

    def test_presets_as_specified(self):
        p = constitution.PRESETS
        self.assertEqual((p["alone"].split, p["alone"].lead, p["alone"].assign, p["alone"].copies,
                          p["alone"].check, p["alone"].dispute),
                         ("code", "asker", "claim", 1, "none", "drop"))
        self.assertEqual((p["fast"].assign, p["fast"].copies, p["fast"].check),
                         ("claim", 1, "none"))
        self.assertEqual((p["board"].assign, p["board"].copies, p["board"].check,
                          p["board"].vanish, p["board"].dispute),
                         ("claim", 1, "peer", "retake", "redo"))
        self.assertEqual((p["foreman"].split, p["foreman"].lead, p["foreman"].assign,
                          p["foreman"].copies, p["foreman"].check, p["foreman"].dispute),
                         ("phone", "strongest", "deal_strength", 1, "peer", "strongest"))
        self.assertEqual((p["pairs"].assign, p["pairs"].copies, p["pairs"].check,
                          p["pairs"].dispute), ("deal", 2, "majority", "strongest"))
        self.assertEqual((p["vote"].assign, p["vote"].copies, p["vote"].check, p["vote"].dispute,
                          p["vote"].merge), ("deal", 3, "majority", "strongest", "majority"))
        self.assertEqual((p["careful"].assign, p["careful"].copies, p["careful"].check,
                          p["careful"].dispute), ("claim", 2, "majority", "ask_owner"))

    def test_validate_rejects_bad_values(self):
        good = constitution.PRESETS["board"]
        bad = [
            replace(good, split="hand"), replace(good, lead="boss"), replace(good, merge="best"),
            replace(good, assign="grab"), replace(good, check="twice"),
            replace(good, vanish="forget"), replace(good, dispute="fight"),
            replace(good, stop="nobody"), replace(good, copies=0), replace(good, copies=1.5),
            replace(good, copies=True), replace(good, chunk_words=0), replace(good, redo_max=-1),
            replace(good, vanish_timeout_s=-1), replace(good, name=""),
            replace(good, check="majority", copies=1),
        ]
        for c in bad:
            with self.assertRaises(ValueError):
                constitution.validate(c)
        with self.assertRaises(ValueError):
            constitution.validate({"name": "x"})
        with self.assertRaises(ValueError) as ctx:
            constitution.validate(replace(good, check="majority", copies=1))
        self.assertIn("majority", str(ctx.exception))

    def test_merge_majority_is_allowed_anywhere(self):
        constitution.validate(replace(constitution.PRESETS["fast"], merge="majority"))

    def test_dict_and_file_round_trip(self):
        for c in constitution.PRESETS.values():
            self.assertEqual(constitution.from_dict(constitution.to_dict(c)), c)
        self.assertEqual(constitution.from_dict({"name": "x"}), Constitution(name="x"))
        with self.assertRaises(ValueError):
            constitution.from_dict({"name": "x", "colour": "red"})
        with self.assertRaises(ValueError):
            constitution.from_dict({"copies": 2})
        with self.assertRaises(ValueError):
            constitution.from_dict({"name": "x", "check": "majority"})
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "c.json")
            constitution.save(constitution.PRESETS["vote"], path)
            self.assertEqual(constitution.load(path), constitution.PRESETS["vote"])

    def test_neighbours(self):
        fields = ["split", "lead", "merge", "assign", "readers", "copies", "check", "checkers",
                  "vanish", "dispute"]
        for c in constitution.PRESETS.values():
            near = constitution.neighbours(c)
            self.assertTrue(near)
            self.assertEqual(len(set(n.name for n in near)), len(near))
            for n in near:
                constitution.validate(n)
                changed = [f for f in fields if getattr(n, f) != getattr(c, f)]
                self.assertEqual(len(changed), 1, n.name)
                f = changed[0]
                self.assertEqual(n.name, "%s+%s=%s" % (c.name, f, getattr(n, f)))
                self.assertEqual(replace(n, name=c.name, **{f: getattr(c, f)}), c)
                self.assertTrue(1 <= n.copies <= 4)

    def test_neighbours_of_board(self):
        board = constitution.PRESETS["board"]
        names = [n.name for n in constitution.neighbours(board)]
        self.assertIn("board+copies=2", names)
        self.assertNotIn("board+copies=0", names)
        self.assertNotIn("board+check=majority", names)      # needs copies of 2 or more
        self.assertIn("board+check=none", names)
        self.assertIn("board+dispute=ask_owner", names)
        # split 1, lead 1, merge 1, assign 2, readers 1, copies 1, check 1, checkers 1, vanish 1, dispute 3
        self.assertEqual(len(names), 13)
        pairs = constitution.PRESETS["pairs"]
        names = [n.name for n in constitution.neighbours(pairs)]
        self.assertNotIn("pairs+copies=1", names)             # majority would be left with 1 copy
        self.assertIn("pairs+copies=3", names)
        top = replace(constitution.PRESETS["vote"], copies=4)
        self.assertNotIn("vote+copies=5", [n.name for n in constitution.neighbours(top)])

    def test_describe(self):
        for c in constitution.PRESETS.values():
            d = constitution.describe(c)
            for f in ["split", "lead", "merge", "assign", "copies", "check", "vanish", "dispute",
                      "stop"]:
                self.assertTrue(isinstance(d[f], str) and d[f], f)
                self.assertNotIn("%", d[f])


class PhonesTest(unittest.TestCase):
    def test_models_table(self):
        m = phones.MODELS
        self.assertEqual(sorted(m), ["gemma-4-e2b", "qwen3.5-0.8b", "qwen3.5-4b"])
        weak, mid, strong = m["qwen3.5-0.8b"], m["gemma-4-e2b"], m["qwen3.5-4b"]
        self.assertEqual((weak["class"], weak["repo"], weak["quant"], weak["decode_tps"],
                          weak["prefill_tps"], weak["strength"]),
                         ("weak", "ggml-org/Qwen3.5-0.8B-GGUF", "Q4_0", 20, 150, 1))
        self.assertEqual((mid["class"], mid["repo"], mid["quant"], mid["decode_tps"],
                          mid["prefill_tps"], mid["strength"]),
                         ("mid", "ggml-org/gemma-4-E2B-it-GGUF", "Q4_0", 30, 250, 2))
        self.assertEqual((strong["class"], strong["repo"], strong["quant"], strong["decode_tps"],
                          strong["prefill_tps"], strong["strength"]),
                         ("strong", "ggml-org/Qwen3.5-4B-GGUF", "Q4_K_M", 12, 100, 3))

    def test_default_population(self):
        pop = phones.default_population()
        self.assertEqual([p.id for p in pop], ["p1", "p2", "p3", "p4", "p5", "p6"])
        self.assertEqual([p.owner for p in pop], ["m1", "m2", "m3", "m4", "m5", "m6"])
        self.assertEqual(sorted(p.strength for p in pop), [1, 1, 2, 2, 2, 3])
        self.assertTrue(all(p.online is None for p in pop))
        self.assertEqual(phones.strongest(pop).id, "p3")

    def test_population(self):
        pop = phones.population(["strong", "weak"], online=[None, [(0, 5), (8, 9)]])
        self.assertEqual(pop[0].model, "qwen3.5-4b")
        self.assertEqual(pop[1].online, [(0.0, 5.0), (8.0, 9.0)])
        with self.assertRaises(ValueError):
            phones.population(["huge"])
        with self.assertRaises(ValueError):
            phones.population(["weak"], online=[None, None])

    def test_online_helpers(self):
        p = phones.population(["mid"], online=[[(2, 5), (8, 9)]])[0]
        always = phones.population(["mid"])[0]
        self.assertTrue(phones.is_online(always, 123.0))
        self.assertEqual(phones.online_until(always, 3.0), float("inf"))
        self.assertEqual(phones.next_online(always, 3.0), 3.0)
        self.assertEqual([phones.is_online(p, t) for t in (0, 2, 4.9, 5, 8, 9)],
                         [False, True, True, False, True, False])
        self.assertEqual(phones.online_until(p, 3), 5)
        self.assertEqual(phones.online_until(p, 6), 6)
        self.assertEqual(phones.next_online(p, 0), 2)
        self.assertEqual(phones.next_online(p, 3), 3)
        self.assertEqual(phones.next_online(p, 5), 8)
        self.assertIsNone(phones.next_online(p, 9))
        self.assertIsNone(phones.offline_since(p, 3))
        self.assertEqual(phones.offline_since(p, 1), 0.0)
        self.assertEqual(phones.offline_since(p, 6), 5)
        self.assertEqual(phones.offline_since(p, 20), 9)

    def test_flaky(self):
        pop = phones.default_population()
        a = phones.flaky(pop, random.Random(7), 1000.0, 60.0, 20.0)
        b = phones.flaky(pop, random.Random(7), 1000.0, 60.0, 20.0)
        self.assertEqual(a, b)
        self.assertTrue(all(p.online is None for p in pop))     # the originals are untouched
        self.assertNotEqual(a[0].online, a[1].online)
        for p in a:
            self.assertTrue(p.online)
            last = 0.0
            for start, end in p.online:
                self.assertTrue(last <= start < end <= 1000.0)
                last = end
            share = sum(end - start for start, end in p.online) / 1000.0
            self.assertTrue(0.4 < share < 1.0)

    def test_strongest_ties_go_to_the_smallest_id(self):
        pop = phones.population(["mid", "weak", "mid"])
        self.assertEqual(phones.strongest(pop).id, "p1")
        self.assertIsNone(phones.strongest([]))


class PromptsTest(unittest.TestCase):
    def test_every_prompt_is_one_user_message_and_reads_back(self):
        made = {
            "extract": prompts.extract("Who  won?", "Cup", "Dana won the cup.", ["Dana", "cup"]),
            "check_finding": prompts.check_finding("Who won?", "Dana won.", "Dana won"),
            "plan": prompts.plan("Who won?"),
            "merge_read": prompts.merge_read("Who won?", [("Cup", "Dana won."), ("B", "x y")]),
            "answer": prompts.answer("Who won?"),
            "check_answer": prompts.check_answer("Who won?", "I think.\nANSWER: Dana"),
            "merge_opinion": prompts.merge_opinion("Who won?", ["ANSWER: Dana", "ANSWER: Gil"]),
        }
        for kind, messages in made.items():
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0]["role"], "user")
            got, fields = prompts.read_back(messages)
            self.assertEqual(got, kind)
            self.assertEqual(fields["question"], "Who won?")
        _, f = prompts.read_back(made["extract"])
        self.assertEqual((f["hints"], f["title"], f["blocks"]),
                         (["Dana", "cup"], "Cup", ["Dana won the cup."]))
        self.assertIn("FOUND:", made["extract"][0]["content"])
        self.assertIn("NOTHING", made["extract"][0]["content"])
        self.assertNotIn("Look for", prompts.extract("q", "t", "x", [])[0]["content"])
        _, f = prompts.read_back(made["check_finding"])
        self.assertEqual((f["claim"], f["blocks"]), ("Dana won", ["Dana won."]))
        _, f = prompts.read_back(made["merge_read"])
        self.assertEqual(f["findings"], [("Cup", "Dana won."), ("B", "x y")])
        self.assertIn("ANSWER: NOT FOUND", made["merge_read"][0]["content"])
        _, f = prompts.read_back(made["merge_opinion"])
        self.assertEqual(f["blocks"], ["ANSWER: Dana", "ANSWER: Gil"])
        self.assertEqual(prompts.read_back([{"role": "user", "content": "hello"}])[0], None)

    def test_parse_extract(self):
        self.assertEqual(prompts.parse_extract("FOUND: Dana won the cup in 2019."),
                         "Dana won the cup in 2019.")
        self.assertEqual(prompts.parse_extract("  found:  x is 3 \n more"), "x is 3")
        self.assertEqual(prompts.parse_extract("**FOUND:** x is 3"), "x is 3")
        self.assertEqual(prompts.parse_extract("<think>FOUND: no</think>\nFOUND: yes it is"),
                         "yes it is")
        for text in ["NOTHING", "nothing.", "Nothing here\nFOUND: x", "FOUND:", "FOUND: NOTHING",
                     "I do not know", "", None]:
            self.assertIsNone(prompts.parse_extract(text), text)

    def test_parse_verdict(self):
        for text in ["SUPPORTED", "supported.", " Supported, because", "**SUPPORTED**"]:
            self.assertTrue(prompts.parse_verdict(text), text)
        for text in ["UNSUPPORTED", "Not supported", "unsupported", "", "yes", None,
                     "The claim is SUPPORTED"]:
            self.assertFalse(prompts.parse_verdict(text), text)

    def test_final_answer(self):
        self.assertEqual(prompts.final_answer("First.\nANSWER: 4\nThen.\nanswer:  5  "), "5")
        self.assertEqual(prompts.final_answer("**ANSWER:** 1,200 NIS"), "1,200 NIS")
        self.assertEqual(prompts.final_answer("ANSWER: NOT FOUND"), "NOT FOUND")
        self.assertIsNone(prompts.final_answer("The answer: 4"))
        self.assertIsNone(prompts.final_answer("ANSWER:"))
        self.assertIsNone(prompts.final_answer(""))


class JobsTest(unittest.TestCase):
    def test_chunks_cut_on_paragraphs(self):
        text = "one two three\n\nfour five six\n\nseven eight nine ten\n\n\n\neleven"
        cut = jobs.chunks([Doc("d", "Title", text)], 7)
        self.assertEqual([c.id for c in cut], ["d#0", "d#1"])
        self.assertEqual(cut[0].text, "one two three\n\nfour five six")
        self.assertEqual(cut[1].text, "seven eight nine ten\n\neleven")
        self.assertTrue(all(c.doc_id == "d" and c.title == "Title" for c in cut))

    def test_chunks_cut_a_long_paragraph(self):
        text = "A b c d. E f g h i j. " + " ".join("w%d" % i for i in range(11))
        cut = jobs.chunks([Doc("d", "T", text)], 5)
        self.assertTrue(all(len(c.text.split()) <= 5 for c in cut))
        self.assertEqual(" ".join(c.text for c in cut).split(), text.split())
        self.assertEqual(cut[0].text, "A b c d.")
        self.assertEqual([c.id for c in cut], ["d#%d" % k for k in range(len(cut))])

    def test_chunks_of_several_docs(self):
        docs = [Doc("a", "A", "x y z"), Doc("b", "B", ""), Doc("c", "C", "p q\n\nr s")]
        cut = jobs.chunks(docs, 2)
        self.assertEqual([c.id for c in cut], ["a#0", "a#1", "c#0", "c#1"])
        self.assertEqual(jobs.chunks([], 100), [])
        whole = jobs.chunks(docs, 350)
        self.assertEqual([c.id for c in whole], ["a#0", "c#0"])
        self.assertEqual(whole[1].text, "p q\n\nr s")

    def test_normalise(self):
        self.assertEqual(jobs.normalise("  The  Eiffel Tower. "), "eiffel tower")
        self.assertEqual(jobs.normalise("1,200 NIS"), "1200")
        self.assertEqual(jobs.normalise("$1,200.00"), "1200")
        self.assertEqual(jobs.normalise("₪ 1200"), "1200")
        self.assertEqual(jobs.normalise("1,234,567"), "1234567")
        self.assertEqual(jobs.normalise("3.50 euros"), "3.50")
        self.assertEqual(jobs.normalise('"An apple"'), "apple")
        self.assertEqual(jobs.normalise("3, 4"), "3, 4")
        self.assertEqual(jobs.normalise("-5"), "-5")

    def test_same_answer(self):
        self.assertTrue(jobs.same_answer("1,200 NIS", "1200"))
        self.assertTrue(jobs.same_answer("Paris.", "paris"))
        self.assertTrue(jobs.same_answer("42", "42 km"))
        self.assertTrue(jobs.same_answer("42.0", "42"))
        self.assertFalse(jobs.same_answer("3 apples", "3 pears"))
        self.assertFalse(jobs.same_answer("41", "42"))
        self.assertFalse(jobs.same_answer("Paris", "London"))
        self.assertFalse(jobs.same_answer(None, "x"))
        self.assertFalse(jobs.same_answer(None, None))


class _Handler(BaseHTTPRequestHandler):
    seen = []
    mode = "ok"

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        _Handler.seen.append((self.path, body))
        if _Handler.mode == "error":
            out, status = b"the model is not loaded", 503
        elif _Handler.mode == "no_usage":
            out = json.dumps({"choices": [{"message": {"content": "one two three four"}}]})
            out, status = out.encode("utf-8"), 200
        else:
            out = json.dumps({"choices": [{"message": {"role": "assistant", "content": "hi"}}],
                              "usage": {"prompt_tokens": 11, "completion_tokens": 2}})
            out, status = out.encode("utf-8"), 200
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


class ModelTest(unittest.TestCase):
    def test_fake_model_records_calls_and_counts_tokens(self):
        fake = FakeModel(lambda model, messages, max_tokens, seed, temperature: "a b c d e f")
        messages = [{"role": "user", "content": "one two three four five six seven eight nine ten"}]
        reply = fake.chat("m", messages, max_tokens=9, seed=4, temperature=0.7)
        self.assertEqual((reply.text, reply.prompt_tokens, reply.completion_tokens),
                         ("a b c d e f", 13, 8))
        self.assertEqual(fake.calls, [{"model": "m", "messages": messages, "max_tokens": 9,
                                       "seed": 4, "temperature": 0.7}])
        whole = FakeModel(lambda *a: Reply("x", 100, 10)).chat("m", messages)
        self.assertEqual(whole, Reply("x", 100, 10))

    def test_fake_model_understands_the_prompts(self):
        fake = FakeModel()
        q = "What is the lab budget per student?"
        text = "The cat sat.\nThe lab budget is 1,200 NIS per student. It rained."
        self.assertEqual(fake.chat("m", prompts.extract(q, "T", text, [])).text,
                         "FOUND: The lab budget is 1,200 NIS per student.")
        self.assertEqual(fake.chat("m", prompts.extract(q, "T", "The cat sat.", [])).text, "NOTHING")
        self.assertEqual(fake.chat("m", prompts.check_finding(q, text, "The lab budget is 1,200")).text,
                         "SUPPORTED")
        self.assertEqual(fake.chat("m", prompts.check_finding(q, text, "The budget is 900")).text,
                         "UNSUPPORTED")
        plan = fake.chat("m", prompts.plan(q)).text.splitlines()
        self.assertEqual(plan, ["lab", "budget", "student"])
        merged = fake.chat("m", prompts.merge_read(q, [("T", "The lab budget is 1,200 NIS.")])).text
        self.assertEqual(prompts.final_answer(merged), "1,200")
        self.assertEqual(prompts.final_answer(fake.chat("m", prompts.merge_read(q, [])).text),
                         "NOT FOUND")
        answer = fake.chat("m", prompts.answer("What is 17 + 25?")).text
        self.assertEqual(prompts.final_answer(answer), "42")
        self.assertEqual(fake.chat("m", prompts.check_answer("What is 17 + 25?", answer)).text,
                         "SUPPORTED")
        self.assertEqual(fake.chat("m", prompts.check_answer("What is 17 + 25?", "ANSWER: 41")).text,
                         "UNSUPPORTED")
        merged = fake.chat("m", prompts.merge_opinion("q", ["ANSWER: 4", "ANSWER: 5", "ANSWER: 5"]))
        self.assertEqual(prompts.final_answer(merged.text), "5")
        self.assertEqual(len(fake.calls), 11)

    def test_cached_model(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "cache.sqlite")
            inner = FakeModel(lambda model, messages, max_tokens, seed, temperature:
                              "reply %s %s" % (model, seed))
            cached = CachedModel(inner, path)
            messages = [{"role": "user", "content": "shalom"}]
            first = cached.chat("m", messages, seed=1)
            again = cached.chat("m", messages, seed=1)
            other = cached.chat("m", messages, seed=2)
            self.assertEqual(first, again)
            self.assertNotEqual(first, other)
            self.assertEqual((cached.hits, cached.misses, len(inner.calls)), (1, 2, 2))
            cached.chat("m2", messages, seed=1)
            cached.chat("m", messages, seed=1, temperature=0.7)
            cached.chat("m", messages, seed=1, max_tokens=5)
            self.assertEqual((cached.hits, cached.misses), (1, 5))
            cached.close()
            # A new object on the same file still knows the replies.
            inner2 = FakeModel(lambda *a: "never asked")
            cached2 = CachedModel(inner2, path)
            self.assertEqual(cached2.chat("m", messages, seed=1), first)
            self.assertEqual((cached2.hits, cached2.misses, len(inner2.calls)), (1, 0, 0))
            cached2.close()

    def test_cached_model_in_threads(self):
        with tempfile.TemporaryDirectory() as folder:
            cached = CachedModel(FakeModel(lambda model, messages, max_tokens, seed, temperature:
                                           "r%d" % seed), os.path.join(folder, "c.sqlite"))
            errors = []

            def work():
                try:
                    for i in range(30):
                        reply = cached.chat("m", [{"role": "user", "content": "x"}], seed=i % 5)
                        if reply.text != "r%d" % (i % 5):
                            errors.append(reply.text)
                except Exception as e:      # the test fails below
                    errors.append(repr(e))

            threads = [threading.Thread(target=work) for _ in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(errors, [])
            self.assertEqual(cached.hits + cached.misses, 180)
            self.assertTrue(cached.hits >= 150)
            cached.close()

    def test_http_model(self):
        server = HTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.daemon = True
        thread.start()
        try:
            base = "http://127.0.0.1:%d" % server.server_address[1]
            model = HttpModel({"gemma-4-e2b": base + "/"}, timeout=10)
            messages = [{"role": "user", "content": "shalom"}]
            _Handler.seen, _Handler.mode = [], "ok"
            reply = model.chat("gemma-4-e2b", messages, max_tokens=7, seed=3, temperature=0.7)
            self.assertEqual(reply, Reply("hi", 11, 2))
            path, body = _Handler.seen[0]
            self.assertEqual(path, "/v1/chat/completions")
            self.assertEqual(body, {"model": "gemma-4-e2b", "messages": messages, "max_tokens": 7,
                                    "seed": 3, "temperature": 0.7,
                                    "chat_template_kwargs": {"enable_thinking": False}})
            _Handler.mode = "no_usage"
            reply = model.chat("gemma-4-e2b", messages)
            self.assertEqual(reply, Reply("one two three four", count_tokens("shalom"), 5))
            _Handler.mode = "error"
            with self.assertRaises(RuntimeError) as ctx:
                model.chat("gemma-4-e2b", messages)
            self.assertIn("503", str(ctx.exception))
            self.assertIn("the model is not loaded", str(ctx.exception))
            with self.assertRaises(RuntimeError):
                model.chat("no-such-model", messages)
        finally:
            server.shutdown()
            server.server_close()
        with self.assertRaises(RuntimeError):
            HttpModel({"m": base}, timeout=2).chat("m", messages)     # nobody listens now


if __name__ == "__main__":
    unittest.main()
