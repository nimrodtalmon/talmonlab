"""The record of API calls (/v1/chat/completions): one SQLite file, calls.db, in the data folder.

Each call: who, when, model, settings, messages, answer, tokens, times, and how it ended.
A member sees and deletes only their own calls; the owner sees everyone's.
The owner's calls are always recorded; other members' only while "everyone" is on (off at first;
the owner turns it on from the Calls page, after telling them).
Python standard library only. Chats from the web page are not recorded here.
"""
import json
import os
import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, user TEXT, model TEXT, first TEXT,
  settings TEXT, messages TEXT, answer TEXT, thinking TEXT, ended TEXT, error TEXT,
  tokens_in INTEGER, tokens_out INTEGER, wait_s REAL, seconds REAL);
CREATE INDEX IF NOT EXISTS calls_user ON calls (user, id);
CREATE TABLE IF NOT EXISTS options (name TEXT PRIMARY KEY, value TEXT);
"""
LIST_COLS = ("id", "at", "user", "model", "first", "ended", "tokens_in", "tokens_out", "seconds")
ALL_COLS = LIST_COLS + ("settings", "messages", "answer", "thinking", "error", "wait_s")


def _like(s):
    return "%" + s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


class Calls:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()  # one writer at a time
        self.ready = False

    def _open(self):
        if not self.ready:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
        c = sqlite3.connect(self.path, timeout=20)
        c.row_factory = sqlite3.Row
        if not self.ready:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript(SCHEMA)
            self.ready = True
        return c

    def _write(self, sql, args=()):
        with self.lock:
            c = self._open()
            try:
                with c:
                    return c.execute(sql, args).rowcount
            finally:
                c.close()

    def _read(self, sql, args=()):
        c = self._open()
        try:
            return c.execute(sql, args).fetchall()
        finally:
            c.close()

    def everyone(self):
        r = self._read("SELECT value FROM options WHERE name='everyone'")
        return bool(r) and r[0]["value"] == "1"

    def set_everyone(self, on):
        self._write("INSERT OR REPLACE INTO options VALUES ('everyone', ?)", ("1" if on else "0",))

    def add(self, at, user, model, body, answer="", thinking="", ended="", error="",
            tokens_in=None, tokens_out=None, wait_s=0.0, seconds=0.0):
        msgs = body.get("messages") or []
        last = next((m["content"] for m in reversed(msgs) if m["role"] == "user"),
                    msgs[-1]["content"] if msgs else "")
        settings = {k: v for k, v in body.items() if k not in ("messages", "stream", "stream_options")}
        self._write(
            "INSERT INTO calls (at,user,model,first,settings,messages,answer,thinking,ended,error,"
            "tokens_in,tokens_out,wait_s,seconds) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (at, user, model, " ".join(last[:600].split())[:140], json.dumps(settings, ensure_ascii=False),
             json.dumps(msgs, ensure_ascii=False), answer, thinking, ended, error,
             tokens_in, tokens_out, round(wait_s, 1), round(seconds, 1)))

    @staticmethod
    def _where(user, q):
        """user None means everyone (only ever passed for the owner)."""
        w, a = [], []
        if user is not None:
            w.append("user = ?")
            a.append(user)
        if q:
            w.append("(messages LIKE ? ESCAPE '\\' OR answer LIKE ? ESCAPE '\\')")
            a += [_like(json.dumps(q, ensure_ascii=False)[1:-1]), _like(q)]  # messages are JSON text
        return (" WHERE " + " AND ".join(w) if w else ""), a

    def page(self, user, q="", before=None, limit=50):
        w, a = self._where(user, q)
        total = self._read("SELECT COUNT(*) AS n FROM calls" + w, a)[0]["n"]
        if before:
            w += (" AND " if w else " WHERE ") + "id < ?"
            a = a + [before]
        rows = self._read("SELECT %s FROM calls%s ORDER BY id DESC LIMIT ?" % (",".join(LIST_COLS), w),
                          a + [limit])
        return {"total": total, "calls": [dict(r) for r in rows]}

    def users(self):
        return [r["user"] for r in self._read("SELECT DISTINCT user FROM calls ORDER BY user")]

    @staticmethod
    def _full(r):
        d = dict(r)
        d["settings"], d["messages"] = json.loads(d["settings"]), json.loads(d["messages"])
        return d

    def get(self, cid, user):
        w, a = self._where(user, "")
        r = self._read("SELECT %s FROM calls%s id = ?" % (",".join(ALL_COLS), w + " AND" if w else " WHERE"),
                       a + [cid])
        return self._full(r[0]) if r else None

    def every(self, user, q=""):
        """All matching calls in full, oldest first, one at a time."""
        w, a = self._where(user, q)
        c = self._open()
        try:
            for r in c.execute("SELECT %s FROM calls%s ORDER BY id" % (",".join(ALL_COLS), w), a):
                yield self._full(r)
        finally:
            c.close()

    def delete(self, cid, user):
        w, a = self._where(user, "")
        return self._write("DELETE FROM calls%s id = ?" % (w + " AND" if w else " WHERE"), a + [cid])

    def delete_matching(self, user, q, upto):
        """Delete the matching calls up to id upto, so calls that arrived meanwhile are kept."""
        w, a = self._where(user, q)
        return self._write("DELETE FROM calls%s id <= ?" % (w + " AND" if w else " WHERE"), a + [upto])
