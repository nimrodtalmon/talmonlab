"""Real phones: the room, the router, and a job run over fake phones in threads."""
import threading
import time
import unittest

from nahil import phones as ph
from nahil.constitution import from_dict
from nahil.engine import run_job
from nahil.live import Gone, LiveModel, Room
from nahil.model import FakeModel
from nahil.types import Doc, Job


def fake_phone(room, pid, token, stop, lazy_s=0.0, log=None):
    """A thread that plays a phone: takes calls and answers them with the fake model."""
    model = FakeModel()

    def loop():
        while not stop.is_set():
            try:
                call = room.next(pid, token, wait_s=0.2)
            except KeyError:
                return
            if call is None:
                continue
            if log is not None:
                log.append((pid, time.time(), "start"))
            if lazy_s:
                time.sleep(lazy_s)
            r = model.chat("x", call["messages"], max_tokens=call["max_tokens"], seed=call["seed"],
                           temperature=call["temperature"])
            if log is not None:
                log.append((pid, time.time(), "end"))
            room.done(pid, token, call["id"], r.text, r.prompt_tokens, r.completion_tokens, lazy_s)
    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return t


def docs(n):
    return [Doc("d%d" % i, "Paper %d" % i, "The club of town %d has %d members. " % (i, 10 + i) * 6)
            for i in range(n)]


LIVE = from_dict({"name": "live", "assign": "lot", "copies": 2, "check": "none",
                  "lead": "strongest", "readers": 2})


class RoomTest(unittest.TestCase):
    def setUp(self):
        self.room = Room(call_timeout_s=3.0, stale_s=30.0)
        self.stop = threading.Event()

    def tearDown(self):
        self.stop.set()

    def join(self, member, cls, **kw):
        return self.room.join(member, "tiny", cls, 20.0, 200.0, device=kw.get("device", member))

    def test_join_view_and_population(self):
        a, _ = self.join("ann", "weak")
        b, _ = self.join("bo", "strong")
        pop = self.room.population()
        self.assertEqual([p.id for p in pop], [a, b])
        self.assertEqual([p.owner for p in pop], ["ann", "bo"])
        self.assertEqual([p.strength for p in pop], [1, 3])
        self.assertEqual(pop[0].model, "phone:" + a)
        self.assertEqual([v["member"] for v in self.room.view()], ["ann", "bo"])

    def test_joining_again_replaces_the_old_phone(self):
        a, _ = self.join("ann", "weak")
        a2, _ = self.join("ann", "weak")
        self.assertEqual([p.id for p in self.room.population()], [a2])
        self.assertNotEqual(a, a2)

    def test_a_wrong_token_is_refused(self):
        a, _ = self.join("ann", "weak")
        with self.assertRaises(KeyError):
            self.room.next(a, "nope", wait_s=0.01)

    def test_a_call_goes_to_its_phone_and_back(self):
        a, ta = self.join("ann", "mid")
        fake_phone(self.room, a, ta, self.stop)
        r = LiveModel(self.room).chat("phone:" + a, [{"role": "user", "content": "What is 2 + 3?"}])
        self.assertTrue(r.text)
        self.assertEqual(self.room.view()[0]["done"], 1)

    def test_real_calls_correct_the_measured_speeds(self):
        a, ta = self.join("ann", "mid")                     # joined with 20 writing, 200 reading
        self.room.submit(a, [{"role": "user", "content": "x"}], 8, 0, 0.0)
        c = self.room.next(a, ta, wait_s=0)
        self.room.done(a, ta, c["id"], "ok", prompt_tokens=400, completion_tokens=40, secs=1.0,
                       read_tps=1000.0, write_tps=60.0)
        p = self.room.population()[0]
        self.assertEqual((p.prefill_tps, p.decode_tps), (600.0, 40.0))
        self.room.submit(a, [{"role": "user", "content": "x"}], 8, 0, 0.0)
        c = self.room.next(a, ta, wait_s=0)                 # too short a call to measure by
        self.room.done(a, ta, c["id"], "ok", prompt_tokens=20, completion_tokens=2, secs=0.1,
                       read_tps=5.0, write_tps=1.0)
        p = self.room.population()[0]
        self.assertEqual((p.prefill_tps, p.decode_tps), (600.0, 40.0))

    def test_the_room_counts_the_replies_given(self):
        a, ta = self.join("ann", "mid")
        self.assertEqual(self.room.answered, 0)
        for text, err in (("ok", None), (None, "out of memory"), ("ok", None)):
            self.room.submit(a, [{"role": "user", "content": "x"}], 8, 0, 0.0)
            c = self.room.next(a, ta, wait_s=0)
            self.room.done(a, ta, c["id"], text, prompt_tokens=20, completion_tokens=2, secs=0.1, error=err)
        self.assertEqual(self.room.answered, 2)             # a failed call is no reply

    def test_a_silent_phone_is_dropped(self):
        a, _ = self.join("ann", "mid")      # nobody plays this phone
        room = self.room
        room.call_timeout_s = 0.3
        with self.assertRaises(Gone):
            LiveModel(room).chat("phone:" + a, [{"role": "user", "content": "hello"}])
        self.assertEqual(room.population(), [])

    def test_a_busy_phone_that_says_it_is_here_is_kept(self):
        t = [1000.0]
        room = Room(stale_s=10.0, clock=lambda: t[0])
        pid, tok = room.join("ann", "tiny", "mid", 20.0, 200.0, device="x")
        room.submit(pid, [{"role": "user", "content": "hello"}], 8, 0, 0.0)
        self.assertIsNotNone(room.next(pid, tok, wait_s=0))
        for _ in range(5):                  # a long call: 40 s, with a sign of life every 8 s
            t[0] += 8
            room.beat(pid, tok)
            self.assertEqual(len(room.population()), 1)
        t[0] += 11                          # then silence
        self.assertEqual(room.population(), [])

    def test_a_phone_that_goes_quiet_fails_its_call_soon(self):
        room = Room(call_timeout_s=60.0, stale_s=0.6)
        pid, tok = room.join("ann", "tiny", "mid", 20.0, 200.0, device="x")
        t0 = time.time()
        with self.assertRaises(Gone):
            LiveModel(room).chat("phone:" + pid, [{"role": "user", "content": "hello"}])
        self.assertLess(time.time() - t0, 3.0)

    def test_a_request_left_waiting_is_no_sign_of_life(self):
        room = Room(stale_s=0.6)
        pid, tok = room.join("ann", "tiny", "mid", 20.0, 200.0, device="x")
        got = []
        t = threading.Thread(target=lambda: got.append(self._next(room, pid, tok)), daemon=True)
        t.start()                           # the phone's request waits on, and the phone is gone
        time.sleep(1.0)
        self.assertEqual(room.population(), [])
        t.join(3)

    @staticmethod
    def _next(room, pid, tok):
        try:
            return room.next(pid, tok, wait_s=2.0)
        except KeyError:
            return "dropped"

    def test_a_phone_that_stops_asking_is_swept(self):
        t = [1000.0]
        room = Room(stale_s=10.0, clock=lambda: t[0])
        room.join("ann", "tiny", "mid", 20.0, 200.0, device="x")
        t[0] += 11
        self.assertEqual(room.population(), [])

    def test_many_calls_run_side_by_side(self):
        ids = []
        log = []
        for name in ("ann", "bo", "cy"):
            pid, tok = self.join(name, "mid")
            ids.append(pid)
            fake_phone(self.room, pid, tok, self.stop, lazy_s=0.3, log=log)
        calls = [("phone:" + pid, [{"role": "user", "content": "What is 1 + %d?" % i}], 32, i, 0.0)
                 for i, pid in enumerate(ids)]
        t0 = time.time()
        replies = LiveModel(self.room).chat_many(calls)
        took = time.time() - t0
        self.assertEqual(len(replies), 3)
        self.assertLess(took, 0.8)          # three calls of 0.3 s each, side by side

    def test_a_job_over_the_room(self):
        toks = {}
        for name, cls in (("ann", "weak"), ("bo", "mid"), ("cy", "mid"), ("di", "strong")):
            pid, tok = self.join(name, cls)
            toks[pid] = tok
            fake_phone(self.room, pid, tok, self.stop)
        pop = self.room.population()
        job = Job(id="j1", owner="ann", kind="read", question="How many members has the club of town 3?",
                  docs=docs(8))
        out = run_job(job, LIVE, pop, LiveModel(self.room), seed=1)
        self.assertEqual(out.status, "done")
        self.assertTrue(out.answer)
        view = dict((v["member"], v) for v in self.room.view())
        self.assertEqual(view["ann"]["done"], 0)            # the weak phone does not read
        self.assertGreater(view["bo"]["done"], 0)
        self.assertGreater(view["di"]["done"], 0)           # the strong phone reads and merges
        self.assertEqual(out.calls, sum(v["done"] for v in view.values()))

    def test_one_phone_alone_does_everything(self):
        pid, tok = self.join("ann", "weak")
        fake_phone(self.room, pid, tok, self.stop)
        job = Job(id="j2", owner="ann", kind="read", question="How many members has the club of town 1?",
                  docs=docs(3))
        out = run_job(job, LIVE, self.room.population(), LiveModel(self.room), seed=1)
        self.assertEqual(out.status, "done")

    def test_a_phone_that_leaves_in_mid_job_fails_the_job_with_a_reason(self):
        a, ta = self.join("ann", "mid")
        b, tb = self.join("bo", "mid")
        fake_phone(self.room, a, ta, self.stop)
        self.room.call_timeout_s = 0.4      # bo never answers
        job = Job(id="j3", owner="ann", kind="read", question="How many members?", docs=docs(4))
        out = run_job(job, LIVE, self.room.population(), LiveModel(self.room), seed=1)
        self.assertEqual(out.status, "failed")
        self.assertEqual([p.owner for p in self.room.population()], ["ann"])


if __name__ == "__main__":
    unittest.main()
