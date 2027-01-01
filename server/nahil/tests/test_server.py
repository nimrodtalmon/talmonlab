"""Tests of server.py over real HTTP, with NAHIL_FAKE=1 and a temporary DATA folder.

Run from the app's folder:  python -m unittest discover -s tests -p "test_server*.py"
While a core module (nahil/engine.py, constitution.py, model.py) is missing, a tiny stub
stands in for it here, so the server can be tested alone.
"""
import importlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import types as pytypes
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="nahil-test-")
os.environ["DATA"] = TMP
os.environ["NAHIL_FAKE"] = "1"

STUBS = []


def missing(name):
    try:
        importlib.import_module("nahil." + name)
        return False
    except ImportError:
        return True


def install_stubs():
    """Stand-ins for the core modules that do not exist yet."""
    from nahil import types as T
    if missing("constitution"):
        m = pytypes.ModuleType("nahil.constitution")
        m.PRESETS = {"solo": T.Constitution(name="solo"),
                     "open": T.Constitution(name="open", copies=2, check="majority", stop="any_member")}
        m.describe = lambda c: "stub constitution " + c.name
        m.to_dict = lambda c: dict(c.__dict__)
        m.from_dict = lambda d: T.Constitution(**d)
        m.validate = lambda c: None
        sys.modules["nahil.constitution"] = m
        STUBS.append("constitution")
    if missing("model"):
        m = pytypes.ModuleType("nahil.model")

        class FakeModel:
            def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
                return T.Reply("stub\nANSWER: 42", 100, 20)

        class CachedModel:
            def __init__(self, inner, path):
                self.inner = inner

            def chat(self, *a, **kw):
                return self.inner.chat(*a, **kw)
        m.FakeModel, m.CachedModel, m.HttpModel = FakeModel, CachedModel, None
        sys.modules["nahil.model"] = m
        STUBS.append("model")
    if missing("engine"):
        m = pytypes.ModuleType("nahil.engine")

        def run_job(job, constitution, phones, model, *, seed=0, deadline_s=None, on_entry=None,
                    should_stop=None, ask_owner=None):
            entries, t, work, status, full = [], 0.0, 0.0, "done", ""

            def add(phone, kind, ref, body):
                e = T.Entry(len(entries), t, phone, kind, ref, body)
                entries.append(e)
                if on_entry:
                    on_entry(e)
            add("", "job", job.id, {"question": job.question})
            for i, p in enumerate(phones[:3]):
                if should_stop and should_stop():
                    status = "stopped"
                    break
                r = model.chat(p.model, [{"role": "user", "content": job.question}])
                d = r.prompt_tokens / p.prefill_tps + r.completion_tokens / p.decode_tps
                t, work, full = t + d, work + d, r.text
                add(p.id, "result", "x%d" % i, {"text": r.text})
            if status == "done":
                add("", "answer", job.id, {"text": full})
            ans = full.rsplit("ANSWER:", 1)[1].strip() if "ANSWER:" in full else None
            return T.Outcome(job.id, ans if status == "done" else None, full if status == "done" else "",
                             status, t, work, 0.0, 0, len(entries) - 2, entries)
        m.run_job = run_job
        sys.modules["nahil.engine"] = m
        STUBS.append("engine")


install_stubs()
import server  # noqa: E402  (after the environment is set)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
HAS_TOURNAMENT = os.path.exists(os.path.join(ROOT, "nahil", "tournament.py"))
DOCS = [{"title": "Trip notes", "text": "The lab trip is on Tuesday. The bus leaves at nine from gate 3."},
        {"title": "Budget", "text": "The budget for the trip is 1200 shekels. Lunch is included."}]


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # A constitution that any member may stop, in case no preset is one.
        from dataclasses import replace
        cons = importlib.import_module("nahil.constitution")
        first = next(iter(cons.PRESETS.values()))
        cons.PRESETS["test-open"] = replace(first, name="test-open", stop="any_member")
        cls.httpd = server.make_server(0)
        cls.base = "http://127.0.0.1:%d/" % cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        importlib.import_module("nahil.constitution").PRESETS.pop("test-open", None)
        shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        server.state["hold"] = False

    def call(self, path, key=None, body=None, raw=None):
        """(status code, parsed JSON or text). body: a JSON POST; raw: POST these bytes."""
        data = raw if raw is not None else json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        if key:
            req.add_header("X-Key", key)
        try:
            with OPENER.open(req, timeout=30) as r:
                code, text, ctype = r.status, r.read().decode("utf-8"), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            code, text, ctype = e.code, e.read().decode("utf-8"), e.headers.get("Content-Type", "")
        return code, json.loads(text) if "json" in ctype else text

    def presets(self):
        return self.call("api/state")[1]["presets"]

    def preset_with_stop(self, who):
        for p in self.presets():
            if p["fields"].get("stop") == who:
                return p["name"]
        return None

    def ask(self, key, kind="opinion", question="What is six times seven?", cons=None, docs=None):
        body = {"kind": kind, "question": question}
        if kind == "read":
            body["docs"] = DOCS if docs is None else docs
        if cons:
            body["constitution"] = cons
        code, j = self.call("api/ask", key, body)
        self.assertEqual(code, 200, j)
        return j["id"]

    def wait(self, jid, key, timeout=60):
        end = time.time() + timeout
        while time.time() < end:
            code, j = self.call("api/job/%s" % jid, key)
            self.assertEqual(code, 200, j)
            if j["status"] in ("done", "stopped", "deadline", "failed"):
                return j
            time.sleep(0.05)
        self.fail("job %s did not end" % jid)

    # ---- state, me, page
    def test_state(self):
        code, s = self.call("api/state")
        self.assertEqual(code, 200)
        self.assertEqual(len(s["phones"]), 6)
        for p in s["phones"]:
            self.assertIn(p["class"], ("weak", "mid", "strong"))
            for k in ("id", "owner", "model", "decode_tps", "prefill_tps", "online"):
                self.assertIn(k, p)
        self.assertEqual(len(s["models"]), 3)
        self.assertEqual({m["id"] for m in s["models"]}, {p["model"] for p in s["phones"]})
        for m in s["models"]:
            self.assertEqual(m["phase"], "ready")  # fake models are always ready
        self.assertTrue(s["presets"])
        for p in s["presets"]:
            self.assertIn("describe", p)
            self.assertIn(p["fields"]["stop"], ("owner", "any_member"))
        self.assertIsInstance(s["queue"], int)
        self.assertFalse(s["tournament"]["running"])

    def test_me(self):
        self.assertEqual(self.call("api/me")[0], 403)
        code, me = self.call("api/me", "alice")
        self.assertEqual(code, 200)
        self.assertEqual(me["name"], "alice")
        self.assertFalse(me["owner"])
        owners = {p["owner"]: p["id"] for p in self.call("api/state")[1]["phones"]}
        self.assertIn(me["member"], owners)
        self.assertEqual(me["phone"]["id"], owners[me["member"]])
        self.assertEqual(self.call("api/me", "alice")[1]["member"], me["member"])  # it stays
        self.assertTrue(self.call("api/me", "Nimrod")[1]["owner"])
        self.assertIn("alice", server.read_json(os.path.join(TMP, "members.json"), {})["names"])

    def test_page_status_and_unknown_paths(self):
        code, text = self.call("status")
        self.assertEqual(code, 200)
        self.assertIn("queue:", text)
        self.assertEqual(self.call("nothing/here")[0], 404)
        self.assertEqual(self.call("api/nothing", "alice")[0], 404)
        self.assertEqual(self.call("api/job/zzz", "alice")[0], 404)
        self.assertEqual(self.call("api/job/000000000000", "alice")[0], 404)
        if os.path.exists(os.path.join(ROOT, "index.html")):
            code, html = self.call("")
            self.assertEqual(code, 200)
            self.assertIn("<html", html)
            self.assertNotIn('fetch("/', html)
            self.assertNotIn("fetch('/", html)

    def test_model_files(self):
        names = ["gemma-4-E2B-it-BF16.gguf", "gemma-4-E2B-it-Q4_0.gguf", "gemma-4-E2B-it-Q8_0.gguf",
                 "mmproj-gemma-4-E2B-it-Q8_0.gguf", "mtp-gemma-4-E2B-it-Q4_0.gguf", "README.md"]
        self.assertEqual(server.model_files(names, "Q4_0"), ["gemma-4-E2B-it-Q4_0.gguf"])
        self.assertEqual(server.model_files(names, "Q4_K_M"), [])
        parts = ["big-Q4_K_M-00002-of-00002.gguf", "big-Q4_K_M-00001-of-00002.gguf"]
        self.assertEqual(server.model_files(parts, "q4_k_m"), sorted(parts))

    # ---- asking
    def test_ask_limits(self):
        ok = {"kind": "opinion", "question": "Is this fine?"}
        self.assertEqual(self.call("api/ask", None, ok)[0], 403)
        bad = [
            dict(ok, kind="sing"),
            dict(ok, question=""),
            dict(ok, question="x" * 2001),
            dict(ok, constitution="no-such-constitution"),
            {"kind": "read", "question": "q"},
            {"kind": "read", "question": "q", "docs": []},
            {"kind": "read", "question": "q", "docs": [{"title": "t", "text": ""}]},
            {"kind": "read", "question": "q", "docs": [{"title": "t", "text": "a"}] * 41},
            {"kind": "read", "question": "q", "docs": [{"title": "t", "text": "a" * 30001}] * 2},
        ]
        for body in bad:
            code, j = self.call("api/ask", "alice", body)
            self.assertEqual(code, 400, body.get("kind"))
            self.assertTrue(j["error"])
        self.assertEqual(self.call("api/ask", "alice", raw=b"{not json")[0], 400)
        self.assertEqual(self.call("api/ask", "alice", raw=b"[1, 2]")[0], 400)
        # at the limits it is accepted
        code, j = self.call("api/ask", "alice", dict(ok, question="x" * 2000))
        self.assertEqual(code, 200, j)
        self.wait(j["id"], "alice")
        docs = [{"title": "t", "text": "a" * 1499}] * 40  # 40 documents, 60,000 characters
        code, j = self.call("api/ask", "alice", {"kind": "read", "question": "q", "docs": docs})
        self.assertEqual(code, 200, j)
        self.wait(j["id"], "alice")
        self.assertEqual(self.call("api/state")[0], 200)  # still alive

    def check_job(self, kind):
        jid = self.ask("bob", kind)
        j = self.wait(jid, "bob")
        self.assertEqual(j["status"], "done", j)
        self.assertEqual(j["member"], "bob")
        self.assertEqual(j["kind"], kind)
        self.assertIsNone(j["position"])
        out = j["outcome"]
        for k in ("answer", "full_answer", "wait_s", "work_s", "wasted_s", "human_questions", "calls"):
            self.assertIn(k, out)
        self.assertGreater(out["work_s"], 0)
        self.assertGreater(out["calls"], 0)
        ns = [e["n"] for e in j["entries"]]
        self.assertTrue(ns)
        self.assertEqual(ns, list(range(len(ns))))  # in order, from 0, none missing
        self.assertEqual(j["next"], len(ns))
        for e in j["entries"]:
            for k in ("t", "phone", "kind", "ref", "body"):
                self.assertIn(k, e)
        since = len(ns) // 2
        part = self.call("api/job/%s?since=%d" % (jid, since), "bob")[1]
        self.assertEqual([e["n"] for e in part["entries"]], ns[since:])
        self.assertEqual(self.call("api/job/%s?since=%d" % (jid, len(ns)), "bob")[1]["entries"], [])
        self.assertEqual(self.call("api/job/%s?since=x" % jid, "bob")[0], 400)
        self.assertEqual(self.call("api/job/%s" % jid)[0], 403)
        saved = server.read_json(os.path.join(TMP, "jobs", jid + ".json"), {})
        self.assertEqual(saved["status"], "done")
        self.assertEqual(len(saved["entries"]), len(ns))
        return j

    def test_read_job(self):
        self.check_job("read")

    def test_opinion_job(self):
        self.check_job("opinion")

    def test_job_on_every_preset(self):
        for p in self.presets():
            j = self.wait(self.ask("carol", "read", cons=p["name"]), "carol")
            self.assertEqual(j["status"], "done", (p["name"], j.get("error")))
            self.assertEqual(j["constitution"], p["name"])

    # ---- the queue
    def test_equal_shares(self):
        server.state["hold"] = True
        a1 = self.ask("eq-a")
        a2 = self.ask("eq-a")
        b1 = self.ask("eq-b")
        pos = [self.call("api/job/%s" % i, "eq-a")[1] for i in (a1, a2, b1)]
        self.assertEqual([p["status"] for p in pos], ["waiting"] * 3)
        self.assertEqual([p["position"] for p in pos], [1, 2, 3])  # nobody has had work yet
        self.assertEqual(self.call("api/state")[1]["queue"], 3)
        server.state["hold"] = False
        server.wake.set()
        done = {i: self.wait(i, "eq-a") for i in (a1, a2, b1)}
        order = sorted(done, key=lambda i: done[i]["run_no"])
        # a1 arrived first; then eq-b, who has had no work, goes before eq-a's second job
        self.assertEqual(order, [a1, b1, a2])

    def test_stop_rights(self):
        strict = self.preset_with_stop("owner")
        self.assertIsNotNone(strict, "no preset with stop == owner")
        server.state["hold"] = True
        j1 = self.ask("st-a", cons=strict)
        code, r = self.call("api/job/%s/stop" % j1, "st-b", {})
        self.assertEqual(code, 403, r)                       # another member: refused
        self.assertEqual(self.call("api/job/%s/stop" % j1, None, {})[0], 403)
        view = self.call("api/job/%s" % j1, "st-b")[1]
        self.assertEqual(view["status"], "waiting")
        self.assertFalse(view["may_stop"])
        self.assertTrue(self.call("api/job/%s" % j1, "st-a")[1]["may_stop"])
        code, r = self.call("api/job/%s/stop" % j1, "st-a", {})
        self.assertEqual((code, r["status"]), (200, "stopped"))  # the job's owner
        j2 = self.ask("st-a", cons=strict)
        code, r = self.call("api/job/%s/stop" % j2, "Nimrod", {})
        self.assertEqual((code, r["status"]), (200, "stopped"))  # the owner account, always
        self.assertEqual(self.call("api/job/000000000000/stop", "st-a", {})[0], 404)
        free = self.preset_with_stop("any_member")
        self.assertIsNotNone(free, "no preset with stop == any_member")
        j3 = self.ask("st-a", cons=free)
        self.assertTrue(self.call("api/job/%s" % j3, "st-b")[1]["may_stop"])
        code, r = self.call("api/job/%s/stop" % j3, "st-b", {})
        self.assertEqual((code, r["status"]), (200, "stopped"))  # any member
        server.state["hold"] = False
        server.wake.set()
        for jid in (j1, j2, j3):
            j = self.wait(jid, "st-a")
            self.assertEqual(j["status"], "stopped")
            self.assertIsNone(j["outcome"]["answer"])
            self.assertFalse(j["may_stop"])
        # stopping a job that has ended changes nothing
        code, r = self.call("api/job/%s/stop" % j1, "st-a", {})
        self.assertEqual((code, r["status"]), (200, "stopped"))

    def test_live_board_and_stop_while_running(self):
        """With a slow model: the board grows while the job runs, and a stop ends it."""
        real = server.make_model

        class Slow:
            def __init__(self, inner):
                self.inner = inner

            def chat(self, *a, **kw):
                time.sleep(0.05)
                return self.inner.chat(*a, **kw)
        server.make_model = lambda cached=False: Slow(real(cached))
        try:
            docs = [{"title": "Note %d" % i, "text": "Note %d says the bus leaves at nine." % i}
                    for i in range(30)]
            jid = self.ask("hila", "read", question="When does the bus leave?", docs=docs)
            seen, running = [], None
            end = time.time() + 30
            while time.time() < end:
                j = self.call("api/job/%s?since=%d" % (jid, len(seen)), "hila")[1]
                seen += j["entries"]
                if j["status"] == "running" and len(seen) >= 3:
                    running = j
                    break
                self.assertIn(j["status"], ("waiting", "running"), "the job ended before it was stopped")
                time.sleep(0.02)
            self.assertIsNotNone(running, "the job never showed entries while running")
            self.assertEqual(running["position"], 0)
            self.assertIsNone(running["outcome"])
            self.assertTrue(running["may_stop"])
            code, r = self.call("api/job/%s/stop" % jid, "hila", {})
            self.assertEqual(code, 200, r)
            j = self.wait(jid, "hila")
            self.assertEqual(j["status"], "stopped")
            seen += self.call("api/job/%s?since=%d" % (jid, len(seen)), "hila")[1]["entries"]
            self.assertEqual([e["n"] for e in seen], list(range(len(seen))))  # pieced together
            self.assertEqual(len(seen), len(j["entries"]))
            if "engine" not in STUBS:
                self.assertIn("stop", [e["kind"] for e in seen])  # the board says it was stopped
        finally:
            server.make_model = real

    def test_recent_jobs(self):
        self.assertEqual(self.call("api/jobs")[0], 403)
        jid = self.ask("dana", "read", question="When does the bus leave?")
        self.wait(jid, "dana")
        code, r = self.call("api/jobs", "erez")  # everybody sees everything
        self.assertEqual(code, 200)
        self.assertLessEqual(len(r["jobs"]), 30)
        mine = [j for j in r["jobs"] if j["id"] == jid]
        self.assertEqual(len(mine), 1)
        self.assertEqual(r["jobs"][0]["id"], jid)  # the newest first
        j = mine[0]
        self.assertEqual((j["member"], j["kind"], j["status"]), ("dana", "read", "done"))
        self.assertEqual(j["question"], "When does the bus leave?")
        for k in ("constitution", "answer"):
            self.assertIn(k, j)
        self.assertNotIn("docs", j)

    # ---- a queue of runs, and the kept copy of every finished run
    def test_tournament_queue(self):
        def idle():
            end = time.time() + 300
            while time.time() < end:
                t = self.call("api/tournament")[1]
                if not t["running"] and not t["queued"]:
                    return t
                time.sleep(0.2)
            self.fail("the tournament did not end")
        idle()
        before = set(self.call("api/tournament/saved")[1]["saved"])
        runs = [{"read": 1, "opinion": 0, "seed": 11, "constitutions": ["fast"], "label": "first"},
                {"read": 1, "opinion": 1, "seed": 12, "constitutions": ["fast"], "label": "second",
                 "phones": ["mid", "mid", "strong"]}]
        self.assertEqual(self.call("api/tournament/queue", "queue-member", {"runs": runs})[0], 403)
        self.assertEqual(self.call("api/tournament/queue", "Nimrod", {"runs": []})[0], 400)
        bad = [runs[0], dict(runs[1], constitutions=["nope"])]
        code, r = self.call("api/tournament/queue", "Nimrod", {"runs": bad})
        self.assertEqual(code, 400, r)
        self.assertIn("run 2", r["error"])
        self.assertFalse(self.call("api/tournament")[1]["running"])     # nothing started
        self.assertEqual(self.call("api/tournament/queue", "Nimrod", {"runs": [dict(runs[0], label="Bad Label")]})[0], 400)
        code, r = self.call("api/tournament/queue", "Nimrod", {"runs": runs})
        self.assertEqual(code, 200, r)
        t = idle()
        self.assertIsNone(t["error"], t["error"])
        self.assertEqual(t["label"], "second")
        new = sorted(set(self.call("api/tournament/saved")[1]["saved"]) - before)
        self.assertEqual(len(new), 2, new)
        self.assertTrue(new[0].endswith("-first.json") and new[1].endswith("-second.json"), new)
        first = self.call("api/tournament/saved?name=" + new[0])[1]["results"]
        second = self.call("api/tournament/saved?name=" + new[1])[1]["results"]
        self.assertEqual(first["meta"]["seed"], 11)
        self.assertEqual(second["meta"]["seed"], 12)
        self.assertEqual(len(second["meta"]["phones"]), 3)
        self.assertEqual(self.call("api/tournament/saved?name=../members.json")[0], 404)
        # a stop drops the runs still waiting
        long_runs = [dict(runs[0], read=6, opinion=6, seed=13, label="a"), dict(runs[0], seed=14, label="b")]
        self.assertEqual(self.call("api/tournament/queue", "Nimrod", {"runs": long_runs})[0], 200)
        self.assertEqual(self.call("api/tournament/stop", "Nimrod", {})[0], 200)
        idle()
        after = set(self.call("api/tournament/saved")[1]["saved"])
        self.assertFalse(any(n.endswith("-b.json") for n in after - before))

    # ---- "alone" is the asker's own phone and no other
    def test_alone_is_one_phone(self):
        jid = self.ask("alone-a", "read", question="When does the bus leave?", cons="alone")
        j = self.wait(jid, "alone-a")
        self.assertEqual(j["status"], "done", j)
        full = self.call("api/job/%s?since=0" % jid, "alone-a")[1]
        phones = set(e.get("phone") for e in full["entries"] if e.get("phone"))
        self.assertEqual(phones, {j["phone"]})
        self.assertAlmostEqual(j["outcome"]["wait_s"], j["outcome"]["work_s"], places=3)
        # and under another rule more than one phone works
        jid = self.ask("alone-a", "read", question="When does the bus leave?", cons="fast")
        self.wait(jid, "alone-a")
        full = self.call("api/job/%s?since=0" % jid, "alone-a")[1]
        self.assertGreater(len(set(e.get("phone") for e in full["entries"] if e.get("phone"))), 1)

    # ---- feedback: the asker says once whether the answer is right
    def test_feedback(self):
        import hashlib
        path = os.path.join(TMP, "feedback.jsonl")
        jid = self.ask("fb-a", "read", question="When does the bus leave?")
        j = self.wait(jid, "fb-a")
        self.assertIsNone(j["feedback"])
        ok = {"job": jid, "right": True}
        # who may send it: a signed-in member, and only the one who asked
        self.assertEqual(self.call("api/feedback", None, ok)[0], 403)
        self.assertEqual(self.call("api/feedback", "fb-b", ok)[0], 403)
        self.assertEqual(self.call("api/feedback", "Nimrod", ok)[0], 403)
        # bad requests
        for bad in ({"job": jid}, {"job": jid, "right": "yes"}, {"job": jid, "right": 1}):
            self.assertEqual(self.call("api/feedback", "fb-a", bad)[0], 400, bad)
        for bad in ({"right": True}, {"job": 7, "right": True}, {"job": "000000000000", "right": True},
                    {"job": "../members", "right": True}):
            self.assertEqual(self.call("api/feedback", "fb-a", bad)[0], 404, bad)
        self.assertFalse(os.path.exists(path) and jid in open(path, encoding="utf-8").read())
        # one tap
        code, r = self.call("api/feedback", "fb-a", ok)
        self.assertEqual((code, r), (200, {"ok": True}))
        lines = [json.loads(x) for x in open(path, encoding="utf-8").read().splitlines()]
        mine = [x for x in lines if x["job"] == jid]
        self.assertEqual(len(mine), 1)
        self.assertEqual(set(mine[0]), {"time", "member", "job", "kind", "constitution", "right"})
        self.assertEqual((mine[0]["member"], mine[0]["kind"], mine[0]["right"]), ("fb-a", "read", True))
        self.assertEqual(mine[0]["constitution"], j["constitution"])
        self.assertTrue(mine[0]["time"])
        # a second send changes nothing, whatever it says
        for again in (ok, {"job": jid, "right": False}):
            code, r = self.call("api/feedback", "fb-a", again)
            self.assertEqual(code, 409, r)
            self.assertTrue(r["error"])
        self.assertEqual(open(path, encoding="utf-8").read().count(jid), 1)
        # the asker's view of the job says what was sent; another member's does not
        self.assertIs(self.call("api/job/%s" % jid, "fb-a")[1]["feedback"], True)
        self.assertIsNone(self.call("api/job/%s" % jid, "fb-b")[1]["feedback"])
        # "no" is kept as false, on another job
        jid2 = self.ask("fb-a")
        self.wait(jid2, "fb-a")
        self.assertEqual(self.call("api/feedback", "fb-a", {"job": jid2, "right": False})[0], 200)
        self.assertIs(self.call("api/job/%s" % jid2, "fb-a")[1]["feedback"], False)
        # a job with no answer (stopped while it waited) takes no feedback
        server.state["hold"] = True
        jid3 = self.ask("fb-a")
        self.assertEqual(self.call("api/feedback", "fb-a", {"job": jid3, "right": True})[0], 400)
        self.assertEqual(self.call("api/job/%s/stop" % jid3, "fb-a", {})[0], 200)
        server.state["hold"] = False
        self.assertEqual(self.call("api/feedback", "fb-a", {"job": jid3, "right": True})[0], 400)
        # after a restart the file still says which jobs have feedback
        server.feedback.clear()
        server.load_feedback()
        self.assertEqual(self.call("api/feedback", "fb-a", ok)[0], 409)
        self.assertIs(server.feedback[jid2], False)
        # the list: for the owner and for agents with the tournament right only
        key = "agent-feedback-key"
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        plain = hashlib.sha256(b"plain-feedback-agent").hexdigest()
        server.AGENTS[digest] = {"name": "Robo3", "tournament": True}
        server.AGENTS[plain] = {"name": "Plain3", "tournament": False}
        try:
            self.assertEqual(self.call("api/feedback")[0], 403)
            self.assertEqual(self.call("api/feedback", "fb-a")[0], 403)
            self.assertEqual(self.call("api/feedback", "plain-feedback-agent")[0], 403)
            self.assertEqual(self.call("api/feedback", "Robo3")[0], 403)  # the name alone is not the key
            for who in ("Nimrod", key):
                code, r = self.call("api/feedback", who)
                self.assertEqual(code, 200, r)
                got = {x["job"]: x["right"] for x in r["feedback"]}
                self.assertEqual((got[jid], got[jid2]), (True, False))
                self.assertNotIn(jid3, got)
        finally:
            server.AGENTS.pop(digest, None)
            server.AGENTS.pop(plain, None)

    def test_feedback_file_with_a_broken_line(self):
        path = os.path.join(TMP, "feedback.jsonl")
        with open(path, "a", encoding="utf-8") as f:
            f.write("not json\n[1, 2]\n")
        code, r = self.call("api/feedback", "Nimrod")
        self.assertEqual(code, 200, r)
        for x in r["feedback"]:
            self.assertIn("job", x)

    # ---- the tournament
    def test_agent_key(self):
        import hashlib
        key = "agent-test-key"
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        server.AGENTS[digest] = {"name": "Robo", "tournament": True}
        server.AGENTS[hashlib.sha256(b"plain-agent").hexdigest()] = {"name": "Plain", "tournament": False}
        try:
            code, me = self.call("api/me", key)
            self.assertEqual((code, me["name"], me["agent"], me["owner"]), (200, "Robo", True, False))
            self.assertEqual(self.call("api/me", "frank")[1]["agent"], False)
            # an agent with the right may start and stop a tournament; one without may not
            bad = {"read": 0, "opinion": 0, "seed": 1, "constitutions": None}
            self.assertIn(self.call("api/tournament/start", key, bad)[0], (400, 503))
            self.assertEqual(self.call("api/tournament/start", "plain-agent", bad)[0], 403)
            # a lab account that happens to carry the agent's name gets no such right
            self.assertEqual(self.call("api/tournament/start", "Robo", bad)[0], 403)
        finally:
            server.AGENTS.pop(digest, None)
            server.AGENTS.pop(hashlib.sha256(b"plain-agent").hexdigest(), None)

    def test_agent_chat(self):
        import hashlib
        key = "agent-chat-key"
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        server.AGENTS[digest] = {"name": "Robo2", "tournament": False}
        try:
            model = next(iter(server.servers))
            call = {"model": model, "messages": [{"role": "user", "content": "Say hello."}], "max_tokens": 20}
            self.assertEqual(self.call("api/chat", "frank", {"calls": [call]})[0], 403)
            self.assertEqual(self.call("api/chat", key, {"calls": []})[0], 400)
            code, r = self.call("api/chat", key, {"calls": [call, {"model": "nope", "messages": [1]}, call]})
            self.assertEqual(code, 200)
            self.assertEqual(len(r["replies"]), 3)
            self.assertIn("text", r["replies"][0])
            self.assertIn("error", r["replies"][1])
            self.assertEqual(r["replies"][0]["text"], r["replies"][2]["text"])
        finally:
            server.AGENTS.pop(digest, None)

    def test_tournament(self):
        body = {"read": 2, "opinion": 2, "seed": 1, "constitutions": None}
        self.assertEqual(self.call("api/tournament/start", "frank", body)[0], 403)
        self.assertEqual(self.call("api/tournament/stop", "frank", {})[0], 403)
        self.assertEqual(self.call("api/tournament/start", None, body)[0], 403)
        code, t = self.call("api/tournament")
        self.assertEqual(code, 200)
        self.assertIn("running", t)
        if not HAS_TOURNAMENT:
            self.assertEqual(self.call("api/tournament/start", "Nimrod", body)[0], 503)
            self.skipTest("nahil/tournament.py does not exist yet: the tournament run was not tested")
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, read=61))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, opinion=81))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, read=0, opinion=0))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, constitutions=["nope"]))[0], 400)
        # its own list of phones, and the amendment search: bad values are refused
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, phones=["huge"]))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, phones=[]))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, phones=["mid"] * 121))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, seeds=[1, 1]))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, seeds="1"))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, constitutions=[{"name": "fast"}]))[0], 400)  # a taken name
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, constitutions=[{"name": "x", "copies": 99}]))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, constitutions=[{"nme": "x"}]))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, communities=99))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, communities="two"))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, evolve="nope"))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, evolve="alone"))[0], 400)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, evolve="fast", rounds=9))[0], 400)
        code, r = self.call("api/tournament/start", "Nimrod", body)
        self.assertEqual(code, 200, r)
        self.assertEqual(self.call("api/tournament/start", "Nimrod", body)[0], 409)  # one at a time
        jid = self.ask("gil")  # a member's job is served while the tournament runs
        self.assertEqual(self.wait(jid, "gil")["status"], "done")
        end = time.time() + 300
        while time.time() < end:
            t = self.call("api/tournament")[1]
            if not t["running"]:
                break
            time.sleep(0.2)
        self.assertFalse(t["running"], "the tournament did not end")
        self.assertIsNone(t["error"], t["error"])
        rows = t["results"]["rows"]
        names = [r["name"] for r in rows]
        self.assertIn("alone", names)  # the baseline: one phone alone
        some = [p["name"] for p in self.presets() if p["name"] not in ("alone", "test-open")]
        for n in some:
            self.assertIn(n, names)
            self.assertIn("alone@" + n, names)
        for r in rows:
            for k in ("accuracy", "wilson_low", "wilson_high", "mean_wait_s", "mean_work_s", "wasted_fraction"):
                self.assertIn(k, r)
            self.assertEqual(r["n"], 4)
        self.assertEqual(t["done"], t["total"])
        self.assertGreater(t["total"], 0)
        self.assertNotIn("tasks", t["results"])  # the short form, for the page
        full = self.call("api/tournament?full=1")[1]["results"]
        self.assertEqual(len(full["tasks"]), 4 * len(rows))
        # asking for the baseline alone is refused
        self.assertEqual(self.call("api/tournament/start", "Nimrod", dict(body, constitutions=["alone"]))[0], 400)
        self.assertTrue(os.path.exists(os.path.join(TMP, "tournament.json")))
        self.assertEqual(self.call("api/tournament/stop", "Nimrod", {})[0], 200)
        # a rule written out in full, and two sets of tasks in one run
        body2 = {"read": 1, "opinion": 1, "seeds": [3, 4],
                 "constitutions": ["fast", {"name": "fast-strongest", "lead": "strongest"}]}
        code, r = self.call("api/tournament/start", "Nimrod", body2)
        self.assertEqual(code, 200, r)
        end = time.time() + 300
        while time.time() < end:
            t = self.call("api/tournament")[1]
            if not t["running"]:
                break
            time.sleep(0.2)
        self.assertFalse(t["running"], "the second tournament did not end")
        self.assertIsNone(t["error"], t["error"])
        full = self.call("api/tournament?full=1")[1]["results"]
        by_name = dict((r["name"], r) for r in full["rows"])
        self.assertIn("fast-strongest", by_name)
        self.assertEqual(by_name["fast-strongest"]["n"], 4)  # 2 seeds, 1 reading and 1 opinion task each
        self.assertEqual(full["setup"]["seeds"], [3, 4])
        ids = set(x["task"] for x in full["tasks"])
        self.assertEqual(len(ids), 4)

    # --- real phones over HTTP: fake phones join the room, take calls and answer them ---

    def phone(self, key, model="qwen3.5-0.8b", stop=None, answer=True):
        code, j = self.call("api/phone/join", key, {"model": model, "decode_tps": 20, "prefill_tps": 200,
                                                     "device": "test-" + key})
        self.assertEqual(code, 200, j)
        fake = importlib.import_module("nahil.model").FakeModel()

        def loop():
            while not stop.is_set():
                code, r = self.call("api/phone/next", key, {"phone": j["phone"], "token": j["token"]})
                if code != 200:
                    return
                c = r.get("call")
                if not c or not answer:
                    continue
                rep = fake.chat("x", c["messages"], max_tokens=c["max_tokens"], seed=c["seed"],
                                temperature=c["temperature"])
                self.call("api/phone/done", key, {"phone": j["phone"], "token": j["token"], "id": c["id"],
                                                  "text": rep.text, "prompt_tokens": rep.prompt_tokens,
                                                  "completion_tokens": rep.completion_tokens, "secs": 0.1})
        if stop is not None:
            threading.Thread(target=loop, daemon=True).start()
        return j

    def wait_job(self, key, jid, secs=20):
        end = time.time() + secs
        while time.time() < end:
            code, j = self.call("api/job/" + jid, key)
            self.assertEqual(code, 200, j)
            if j["status"] in ("done", "failed", "stopped", "deadline"):
                return j
            time.sleep(0.1)
        self.fail("the job did not end")

    def clear_room(self):
        r = server.room()
        for v in r.view():
            with r.cond:
                r._drop(v["id"], "test over")

    def test_the_phone_page_and_its_library_are_served_isolated(self):
        req = urllib.request.Request(self.base + "phone")
        with OPENER.open(req, timeout=30) as r:
            self.assertEqual(r.status, 200)
            self.assertEqual(r.headers.get("Cross-Origin-Opener-Policy"), "same-origin")
            self.assertEqual(r.headers.get("Cross-Origin-Embedder-Policy"), "require-corp")
        with OPENER.open(self.base + "lib/wllama/index.js", timeout=30) as r:
            self.assertIn("javascript", r.headers.get("Content-Type"))
        with OPENER.open(self.base + "lib/wllama/wllama.wasm", timeout=30) as r:
            self.assertEqual(r.headers.get("Content-Type"), "application/wasm")
        code, _ = self.call("lib/../server.py")
        self.assertEqual(code, 404)

    def test_the_phone_page_with_a_slash_goes_to_the_page(self):
        with OPENER.open(self.base + "phone/", timeout=30) as r:      # the opener follows the redirect
            self.assertEqual(r.status, 200)
            self.assertTrue(r.geturl().endswith("/phone"))
            self.assertIn(b"lib/wllama", r.read())

    def test_the_room_needs_a_member(self):
        self.assertEqual(self.call("api/room")[0], 403)
        self.assertEqual(self.call("api/phone/join", None, {"model": "qwen3.5-0.8b"})[0], 403)

    def test_join_is_checked(self):
        self.assertEqual(self.call("api/phone/join", "ann", {"model": "nope", "decode_tps": 20, "prefill_tps": 200})[0], 400)
        self.assertEqual(self.call("api/phone/join", "ann", {"model": "qwen3.5-0.8b", "decode_tps": 0, "prefill_tps": 200})[0], 400)
        self.assertEqual(self.call("api/phone/next", "ann", {"phone": "f999", "token": "x"})[0], 410)

    def test_asking_an_empty_room_is_refused(self):
        self.clear_room()
        code, j = self.call("api/room/ask", "ann", {"question": "What is 2 + 2?"})
        self.assertEqual(code, 409, j)

    def test_a_live_job_over_four_phones(self):
        self.clear_room()
        stop = threading.Event()
        try:
            self.phone("ann", "qwen3.5-0.8b", stop)
            self.phone("bo", "gemma-4-e2b", stop)
            self.phone("cy", "gemma-4-e2b", stop)
            self.phone("di", "qwen3.5-4b", stop)
            code, view = self.call("api/room", "ann")
            self.assertEqual([p["member"] for p in view["phones"]], ["ann", "bo", "cy", "di"])
            self.assertEqual([p["class"] for p in view["phones"]], ["weak", "mid", "mid", "strong"])
            code, j = self.call("api/room/ask", "ann", {"question": "What is the budget for the trip?", "docs": DOCS, "house": False})
            self.assertEqual(code, 200, j)
            job = self.wait_job("ann", j["id"])
            self.assertEqual(job["status"], "done", job)
            self.assertTrue(job["live"])
            self.assertIsNotNone(job["real_s"])
            self.assertEqual(len(job["phones"]), 4)
            self.assertTrue(job["outcome"]["answer"])
            self.assertIsNone(job["got"])             # the count of replies is for a running job
            code, view = self.call("api/room", "ann")
            done = dict((p["member"], p["done"]) for p in view["phones"])
            self.assertEqual(done["ann"], 0)          # the weak phone does not read
            self.assertGreater(done["di"], 0)         # the strong phone writes the answer
        finally:
            stop.set()

    def test_an_opinion_question_and_a_sample(self):
        self.clear_room()
        stop = threading.Event()
        try:
            self.phone("ann", "qwen3.5-0.8b", stop)
            code, j = self.call("api/room/ask", "ann", {"question": "What is six times seven?"})
            self.assertEqual(code, 200, j)
            self.assertEqual(self.wait_job("ann", j["id"])["status"], "done")
            code, smp = self.call("api/room/sample", "ann")
            self.assertEqual(code, 200)
            self.assertEqual(len(smp["docs"]), 8)
            self.assertTrue(smp["question"] and smp["answer"])
        finally:
            stop.set()

    def test_a_phone_that_goes_silent_is_dropped_and_the_job_starts_again(self):
        self.clear_room()
        stop = threading.Event()
        old = server.room().call_timeout_s
        server.room().call_timeout_s = 1.0
        try:
            self.phone("bo", "gemma-4-e2b", stop)
            self.phone("cy", "gemma-4-e2b", stop, answer=False)     # takes calls and never answers
            code, j = self.call("api/room/ask", "bo", {"question": "What is the budget for the trip?", "docs": DOCS, "house": False})
            self.assertEqual(code, 200, j)
            job = self.wait_job("bo", j["id"])
            self.assertEqual(job["status"], "done", job)
            self.assertEqual([p["member"] for p in job["phones"]], ["bo"])
        finally:
            server.room().call_timeout_s = old
            stop.set()

    def test_the_labs_machine_as_a_strong_member(self):
        self.clear_room()
        stop = threading.Event()
        try:
            self.phone("ann", "qwen3.5-0.8b", stop)
            self.phone("bo", "qwen3.5-0.8b", stop)
            code, view = self.call("api/room", "ann")
            self.assertTrue(view["house"]["ready"])
            code, j = self.call("api/room/ask", "ann", {"question": "What is the budget for the trip?", "docs": DOCS})
            self.assertEqual(code, 200, j)
            job = self.wait_job("ann", j["id"])
            self.assertEqual(job["status"], "done", job)
            self.assertEqual([p["member"] for p in job["phones"]], ["ann", "bo", "lab"])
            board = job["entries"]
            readers = set(e["phone"] for e in board if e["kind"] == "result")
            self.assertEqual(readers, set(p["id"] for p in job["phones"] if p["member"] != "lab"))   # the phones read
            mergers = set(e["phone"] for e in board if e["kind"] == "merge" and e["phone"])
            self.assertEqual(mergers, set(["lab"]))                       # the lab's machine writes the answer
            # and without it, the phones do everything
            code, j = self.call("api/room/ask", "ann", {"question": "What is the budget for the trip?", "docs": DOCS,
                                                        "house": False})
            job = self.wait_job("ann", j["id"])
            self.assertEqual([p["member"] for p in job["phones"]], ["ann", "bo"])
        finally:
            stop.set()

    def test_the_rooms_rules_follow_who_is_there(self):
        P = importlib.import_module("nahil.types").Phone
        def ph(*strengths):
            return [P(id="x%d" % i, owner="o", model="m", decode_tps=1, prefill_tps=1, strength=s)
                    for i, s in enumerate(strengths)]
        self.assertEqual(server.live_rules(ph(1, 1))["readers"], 1)             # weak phones alone read
        self.assertEqual(server.live_rules(ph(1, 1, 3))["readers_max"], 2)      # a strong one only writes the answer
        self.assertEqual(server.live_rules(ph(1, 2, 3))["readers"], 2)          # with a mid one, the weak do not read
        self.assertEqual(server.live_rules(ph(3, 3))["readers_max"], 0)         # strong ones alone read too

    def test_the_models_runner_leaves_live_jobs_alone(self):
        self.clear_room()
        stop = threading.Event()
        try:
            self.phone("ann", "qwen3.5-0.8b", stop)
            server.state["hold"] = True         # the simulated swarm is on hold; the room is not
            code, j = self.call("api/room/ask", "ann", {"question": "What is 2 + 3?"})
            self.assertEqual(self.wait_job("ann", j["id"])["status"], "done")
        finally:
            stop.set()


STUB_LLAMA = r"""#!%s
# A stand-in for llama-server: /health, and chat replies from the core's fake model.
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from nahil.model import fake_reply



class H(BaseHTTPRequestHandler):
    def reply(self, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply({"status": "ok"})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        assert req["chat_template_kwargs"] == {"enable_thinking": False}
        self.reply({"choices": [{"message": {"content": fake_reply(req["messages"])}}],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 10}})

    def log_message(self, *a):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), H).serve_forever()
"""


class Accounts(server.BaseHTTPRequestHandler):
    """A stand-in for the llm app's /api/me."""
    KEYS = {"key-of-dana": "dana", "key-of-nimrod": "Nimrod"}

    def do_GET(self):
        name = self.KEYS.get(self.headers.get("X-Key", "")) if self.path == "/api/me" else None
        body = json.dumps({"name": name} if name else {"error": "sign in needed"}).encode("utf-8")
        self.send_response(200 if name else 403)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def free_ports(n):
    """A port p such that p .. p+n-1 are all free."""
    import random
    import socket
    for _ in range(200):
        p = random.randrange(21000, 60000)
        socks = []
        try:
            for i in range(n):
                s = socket.socket()
                socks.append(s)
                s.bind(("127.0.0.1", p + i))
            return p
        except OSError:
            continue
        finally:
            for s in socks:
                s.close()
    raise RuntimeError("no free ports")


@unittest.skipUnless(sys.platform.startswith("linux"), "needs Linux: a script stands in for llama-server")
@unittest.skipIf(STUBS, "the core is not complete yet: %s" % ", ".join(STUBS))
class ModelServersTest(unittest.TestCase):
    """The server without NAHIL_FAKE: its own model servers, and keys checked with the accounts app."""

    def setUp(self):
        import subprocess
        self.subprocess = subprocess
        self.tmp = tempfile.mkdtemp(prefix="nahil-test-real-")
        exe = os.path.join(self.tmp, "llama", "llama-server")
        os.makedirs(os.path.dirname(exe))
        with open(exe, "w", encoding="utf-8") as f:
            f.write(STUB_LLAMA % sys.executable)
        os.chmod(exe, 0o755)
        for mid, v in server.model_table().items():  # the models are "downloaded" already
            d = os.path.join(self.tmp, "models", mid)
            os.makedirs(d)
            for name in ("model-%s.gguf" % v["quant"], "complete.txt"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write("x")
        self.accounts = server.ThreadingHTTPServer(("127.0.0.1", 0), Accounts)
        threading.Thread(target=self.accounts.serve_forever, daemon=True).start()
        self.port = free_ports(4)
        self.base = "http://127.0.0.1:%d/" % self.port
        self.proc = None

    def tearDown(self):
        self.stop_app()
        for pid in self.pids().values():
            try:
                os.kill(pid, 15)
            except OSError:
                pass
        self.accounts.shutdown()
        self.accounts.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def start_app(self):
        env = dict(os.environ, DATA=self.tmp, PYTHONPATH=ROOT,
                   NAHIL_LLM_APP="http://127.0.0.1:%d" % self.accounts.server_address[1])
        env.pop("NAHIL_FAKE", None)
        self.proc = self.subprocess.Popen([sys.executable, os.path.join(ROOT, "server.py"), str(self.port)],
                                          env=env, cwd=ROOT, stdout=self.subprocess.DEVNULL,
                                          stderr=self.subprocess.DEVNULL)
        end = time.time() + 20
        while time.time() < end:
            try:
                return OPENER.open(self.base + "status", timeout=2).close()
            except OSError:
                time.sleep(0.1)
        self.fail("the server did not start")

    def stop_app(self):
        if self.proc is not None:
            self.proc.terminate()
            self.proc.wait(10)
            self.proc = None

    def pids(self):
        out = {}
        for fn in os.listdir(self.tmp):
            if fn.startswith("llama-") and fn.endswith(".pid"):
                out[fn] = int(server.read_json(os.path.join(self.tmp, fn), 0))
        return out

    def call(self, path, key=None, body=None):
        req = urllib.request.Request(self.base + path, headers={"Content-Type": "application/json"},
                                     data=json.dumps(body).encode("utf-8") if body is not None else None)
        if key:
            req.add_header("X-Key", key)
        try:
            with OPENER.open(req, timeout=30) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def run_job(self, key):
        code, j = self.call("api/ask", key, {"kind": "opinion", "question": "What is 17 + 25?"})
        self.assertEqual(code, 200, j)
        end = time.time() + 90
        while time.time() < end:
            j = self.call("api/job/" + j["id"], key)[1]
            if j["status"] not in ("waiting", "running"):
                return j
            time.sleep(0.1)
        self.fail("the job did not end; models: %s" % self.call("api/state")[1]["models"])

    def test_keys_models_and_leftovers(self):
        self.start_app()
        s = self.call("api/state")[1]
        self.assertFalse(s["fake"])
        self.assertEqual([m["phase"] for m in s["models"]], ["asleep"] * 3)  # nothing starts at boot
        self.assertEqual(self.pids(), {})
        # keys are checked with the accounts app
        self.assertEqual(self.call("api/me")[0], 403)
        self.assertEqual(self.call("api/me", "a-wrong-key")[0], 403)
        me = self.call("api/me", "key-of-dana")[1]
        self.assertEqual((me["name"], me["owner"]), ("dana", False))
        self.assertTrue(self.call("api/me", "key-of-nimrod")[1]["owner"])
        self.assertEqual(self.call("api/tournament/stop", "key-of-dana", {})[0], 403)
        # the first job wakes the models and waits for them
        j = self.run_job("key-of-dana")
        self.assertEqual((j["status"], j["outcome"]["answer"], j["member"]), ("done", "42", "dana"))
        self.assertGreater(j["outcome"]["calls"], 0)
        s = self.call("api/state")[1]
        self.assertEqual([m["phase"] for m in s["models"]], ["ready"] * 3)
        first = self.pids()
        self.assertEqual(len(first), 3)
        self.assertEqual(self.call("api/warm", "key-of-dana", {})[0], 200)
        self.assertEqual(self.call("api/warm", None, {})[0], 403)
        # the app is restarted and its model servers are left behind, holding the ports
        self.stop_app()
        for pid in first.values():
            os.kill(pid, 0)  # still alive
        self.start_app()
        j = self.run_job("key-of-dana")
        self.assertEqual((j["status"], j["outcome"]["answer"]), ("done", "42"))
        second = self.pids()
        self.assertEqual(len(second), 3)
        for fn, pid in first.items():
            self.assertNotEqual(second[fn], pid)  # replaced by new ones
            time.sleep(0.2)
            try:  # the old one is gone (or a zombie of ours no more)
                with open("/proc/%d/cmdline" % pid, "rb") as f:
                    self.assertNotIn(b"llama-server", f.read())
            except OSError:
                pass


if __name__ == "__main__":
    unittest.main()
