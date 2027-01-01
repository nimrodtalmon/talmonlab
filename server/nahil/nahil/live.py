"""Real phones: a room that members' phones join, and a model backend that sends each call
to the phone that is to make it.

The engine does not change: a real phone is a types.Phone whose `model` is "phone:<id>", and
LiveModel.chat routes a call by that name to the phone's own queue. The phone (a page in its
browser) asks for its next call, runs its model, and reports the reply. Speeds are the ones the
phone measured when it joined, so the simulated clock of a job is an estimate of the real one.
"""
import secrets
import threading
import time

from .types import Phone, Reply

PREFIX = "phone:"
STRENGTH = {"weak": 1, "mid": 2, "strong": 3}


class Gone(RuntimeError):
    """The phone that was to make a call did not answer."""


class _Call:
    def __init__(self, cid, messages, max_tokens, seed, temperature):
        self.id = cid
        self.body = {"id": cid, "messages": messages, "max_tokens": int(max_tokens),
                     "seed": int(seed), "temperature": float(temperature)}
        self.reply = None
        self.error = None
        self.given = None       # when the phone took it
        self.event = threading.Event()


class Room:
    """The phones that are here now. All methods are safe to call from several threads."""

    def __init__(self, call_timeout_s=300.0, stale_s=30.0, clock=time.time):
        self.call_timeout_s = float(call_timeout_s)
        self.stale_s = float(stale_s)
        self.clock = clock
        self.cond = threading.Condition()
        self.phones = {}        # id -> record
        self.seq = 0
        self.answered = 0       # replies that phones have given, ever: for showing a job's progress

    # --- the phone's side ---

    def join(self, member, model, cls, decode_tps, prefill_tps, device=""):
        """A phone joins. Returns (phone id, token). A member's earlier phone of the same
        device name is replaced, so reloading the page does not leave a ghost behind."""
        if cls not in STRENGTH:
            raise ValueError("unknown class %r (use weak, mid or strong)" % (cls,))
        decode_tps, prefill_tps = float(decode_tps), float(prefill_tps)
        if not (0.05 <= decode_tps <= 10000 and 0.05 <= prefill_tps <= 100000):
            raise ValueError("the measured speeds are out of range")
        with self.cond:
            for pid, rec in list(self.phones.items()):
                if rec["member"] == member and rec["device"] == device:
                    self._drop(pid, "the phone joined again")
            self.seq += 1
            pid = "f%d" % self.seq
            self.phones[pid] = {"id": pid, "token": secrets.token_hex(16), "member": member,
                                "model": str(model)[:60], "class": cls, "device": str(device)[:60],
                                "decode_tps": decode_tps, "prefill_tps": prefill_tps,
                                "joined": self.clock(), "seen": self.clock(), "queue": [],
                                "current": None, "done": 0, "work_s": 0.0}
            return pid, self.phones[pid]["token"]

    def _rec(self, pid, token):
        rec = self.phones.get(pid)
        if rec is None or not secrets.compare_digest(rec["token"], str(token or "")):
            raise KeyError("no such phone in the room")
        return rec

    def next(self, pid, token, wait_s=20.0):
        """The phone's next call, or None after wait_s with nothing to do."""
        end = self.clock() + wait_s
        with self.cond:
            # Seen when it asks, and not while it waits here: a phone that has gone away leaves
            # its waiting request behind, and that must not count as a sign of life.
            self._rec(pid, token)["seen"] = self.clock()
            while True:
                rec = self._rec(pid, token)
                if rec["current"] is not None:      # asked again without reporting: give it again
                    return rec["current"].body
                if rec["queue"]:
                    call = rec["queue"].pop(0)
                    call.given = self.clock()
                    rec["current"] = call
                    return call.body
                left = end - self.clock()
                if left <= 0:
                    return None
                self.cond.wait(min(left, 1.0))

    def done(self, pid, token, call_id, text=None, prompt_tokens=0, completion_tokens=0,
             secs=0.0, error=None, read_tps=None, write_tps=None):
        with self.cond:
            rec = self._rec(pid, token)
            rec["seen"] = self.clock()
            call = rec["current"]
            if call is None or call.id != call_id:
                return False
            rec["current"] = None
            if error:
                call.error = str(error)[:300]
            else:
                call.reply = Reply(str(text or ""), max(1, int(prompt_tokens)),
                                   max(1, int(completion_tokens)))
                rec["done"] += 1
                self.answered += 1
                rec["work_s"] += max(0.0, float(secs))
                # The speeds a phone measured when it joined come from one short call. A real
                # call that was long enough to measure moves them halfway to what it showed.
                if read_tps and int(prompt_tokens) >= 100 and 0.05 <= float(read_tps) <= 100000:
                    rec["prefill_tps"] = (rec["prefill_tps"] + float(read_tps)) / 2
                if write_tps and int(completion_tokens) >= 16 and 0.05 <= float(write_tps) <= 10000:
                    rec["decode_tps"] = (rec["decode_tps"] + float(write_tps)) / 2
            call.event.set()
            self.cond.notify_all()
            return True

    def beat(self, pid, token):
        """The phone says it is still here (its page does so every few seconds, also while its
        model is busy with a call)."""
        with self.cond:
            self._rec(pid, token)["seen"] = self.clock()

    def leave(self, pid, token):
        with self.cond:
            self._rec(pid, token)
            self._drop(pid, "the phone left")

    def _drop(self, pid, why):
        rec = self.phones.pop(pid, None)
        if rec is None:
            return
        for call in ([rec["current"]] if rec["current"] else []) + rec["queue"]:
            call.error = why
            call.event.set()
        self.cond.notify_all()

    # --- the engine's side ---

    def sweep(self):
        """Drop the phones that have not asked for work for a while."""
        with self.cond:
            now = self.clock()
            for pid, rec in list(self.phones.items()):
                if now - rec["seen"] > self.stale_s:
                    self._drop(pid, "the phone stopped answering")

    def population(self):
        """The phones here now, as the engine's Phone records, in the order they joined."""
        self.sweep()
        with self.cond:
            return [Phone(id=r["id"], owner=r["member"], model=PREFIX + r["id"],
                          decode_tps=r["decode_tps"], prefill_tps=r["prefill_tps"],
                          strength=STRENGTH[r["class"]])
                    for r in sorted(self.phones.values(), key=lambda r: r["joined"])]

    def view(self):
        self.sweep()
        with self.cond:
            return [{"id": r["id"], "member": r["member"], "model": r["model"], "class": r["class"],
                     "device": r["device"], "decode_tps": round(r["decode_tps"], 1),
                     "prefill_tps": round(r["prefill_tps"], 1), "done": r["done"],
                     "busy": r["current"] is not None or bool(r["queue"]),
                     "work_s": round(r["work_s"], 1)}
                    for r in sorted(self.phones.values(), key=lambda r: r["joined"])]

    def submit(self, pid, messages, max_tokens, seed, temperature):
        with self.cond:
            rec = self.phones.get(pid)
            if rec is None:
                raise Gone("phone %s is not in the room" % (pid,))
            call = _Call(secrets.token_hex(8), messages, max_tokens, seed, temperature)
            rec["queue"].append(call)
            self.cond.notify_all()
            return call

    def collect(self, pid, call):
        """Wait for a call's reply. A phone that stops saying it is here, or that holds a call
        for too long, is dropped, and the call fails."""
        end = self.clock() + self.call_timeout_s
        while not call.event.wait(0.5):
            self.sweep()
            if self.clock() >= end:
                with self.cond:
                    self._drop(pid, "the phone did not answer in time")
        if call.reply is None:
            raise Gone("phone %s: %s" % (pid, call.error or "no answer"))
        return call.reply


class LiveModel:
    """The engine's model backend over a Room. A model name that is not a phone of the room
    goes to `house`, another backend (the lab's own machine, when it takes part as a member)."""

    def __init__(self, room, house=None):
        self.room = room
        self.house = house

    def _pid(self, model):
        return model[len(PREFIX):] if str(model).startswith(PREFIX) else None

    def _house(self, model, messages, max_tokens, seed, temperature):
        if self.house is None:
            raise RuntimeError("not a phone in the room: %r" % (model,))
        return self.house.chat(model, messages, max_tokens=max_tokens, seed=seed, temperature=temperature)

    def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
        pid = self._pid(model)
        if pid is None:
            return self._house(model, messages, max_tokens, seed, temperature)
        return self.room.collect(pid, self.room.submit(pid, messages, max_tokens, seed, temperature))

    def chat_many(self, calls):
        """Calls as (model, messages, max_tokens, seed, temperature). Every phone gets its own
        at once and works through them; the replies come back in the order of the calls."""
        out = [None] * len(calls)
        sent, own = [], []
        for i, (model, messages, max_tokens, seed, temperature) in enumerate(calls):
            pid = self._pid(model)
            if pid is None:
                own.append(i)
            else:
                sent.append((i, pid, self.room.submit(pid, messages, max_tokens, seed, temperature)))
        errors = []

        def run_own():
            for i in own:
                try:
                    out[i] = self._house(*calls[i])
                except Exception as e:      # reported below, from the calling thread
                    errors.append(e)
                    return
        t = threading.Thread(target=run_own, daemon=True)
        t.start()
        try:
            for i, pid, call in sent:
                out[i] = self.room.collect(pid, call)
        finally:
            t.join()
        if errors:
            raise errors[0]
        return out
