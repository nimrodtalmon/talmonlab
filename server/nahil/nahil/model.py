"""Model backends: HttpModel (an OpenAI-style server), FakeModel (tests), CachedModel."""
import hashlib
import json
import re
import sqlite3
import threading
import urllib.error
import urllib.request

from . import prompts
from .jobs import same_answer
from .types import Reply


def count_tokens(text):
    """A rough token count for when the server gives none: 1.3 tokens for each word."""
    return int(round(1.3 * len(str(text).split())))


def _prompt_tokens(messages):
    return count_tokens(" ".join(str(m.get("content", "")) for m in messages))


class HttpModel:
    """Models served by OpenAI-style servers (llama.cpp's llama-server), one base URL each.

    `urls` maps a model id to a base URL such as "http://127.0.0.1:6202". The servers are
    expected to be local, so system proxy settings are not used.
    """

    def __init__(self, urls, timeout=600):
        self.urls = dict(urls)
        self.timeout = timeout
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
        if model not in self.urls:
            raise RuntimeError("no server URL for model %r" % (model,))
        url = self.urls[model].rstrip("/") + "/v1/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "seed": seed,
            "temperature": temperature,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                         headers={"Content-Type": "application/json"},
                                         method="POST")
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError("model %s: HTTP %s from %s: %s" % (model, e.code, url, body))
        except (urllib.error.URLError, OSError) as e:
            raise RuntimeError("model %s: cannot reach %s: %s" % (model, url, e))
        try:
            data = json.loads(raw)
            text = data["choices"][0]["message"].get("content") or ""
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise RuntimeError("model %s: unexpected reply from %s: %s" % (model, url, raw[:300]))
        usage = data.get("usage") or {}
        prompt_tokens = usage.get("prompt_tokens")
        completion_tokens = usage.get("completion_tokens")
        if prompt_tokens is None:
            prompt_tokens = _prompt_tokens(messages)
        if completion_tokens is None:
            completion_tokens = count_tokens(text)
        return Reply(text, int(prompt_tokens), int(completion_tokens))


# --- FakeModel ---

_STOP = set("the and for are was were with that this what when where which who whom how many "
            "much does did from into have has had not its his her their your you about than "
            "then there here will would can could should per one".split())


def _words(text):
    """The set of content words of a text."""
    return set(w for w in re.findall(r"[a-z0-9]+", str(text).lower())
               if len(w) >= 3 and w not in _STOP)


def _sum(question):
    """The value of the first "a + b" (or -, *, x) in the question, as a string, or None."""
    m = re.search(r"(\d+)\s*([+\-*x])\s*(\d+)", question)
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(3))
    if m.group(2) == "+":
        return str(a + b)
    if m.group(2) == "-":
        return str(a - b)
    return str(a * b)


def fake_reply(messages):
    """A simple, fixed behaviour for every prompt of prompts.py. No model, no randomness."""
    kind, f = prompts.read_back(messages)
    question = f["question"]
    asked = _words(question) | _words(" ".join(f["hints"]))
    block = f["blocks"][0] if f["blocks"] else ""

    if kind == "extract":
        # The sentence that shares the most words with the question, if it shares enough.
        best, best_score = None, 0
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", block):
            score = len(asked & _words(sentence))
            if score > best_score:
                best, best_score = sentence.strip(), score
        if best is not None and best_score >= min(2, len(asked)):
            return "FOUND: " + best
        return "NOTHING"

    if kind == "check_finding":
        missing = _words(f["claim"]) - _words(block)
        return "UNSUPPORTED" if missing else "SUPPORTED"

    if kind == "plan":
        seen = []
        for w in re.findall(r"[a-z0-9]+", question.lower()):
            if w in _words(w) and w not in seen:
                seen.append(w)
        return "\n".join(seen[:3])

    if kind == "merge_read":
        best, best_score = None, -1
        for title, text in f["findings"]:
            score = len(asked & _words(text))
            if score > best_score:
                best, best_score = (title, text), score
        if best is None:
            return "The findings do not answer the question.\nANSWER: NOT FOUND"
        # A short answer: a number of the finding that the question does not hold, if any.
        numbers = re.findall(r"\d[\d,]*(?:\.\d+)?", best[1])
        new = [x for x in numbers if x not in question]
        short = (new or numbers or [best[1].rstrip(".")])[0]
        return 'The finding from "%s" answers the question.\nANSWER: %s' % (best[0], short)

    if kind == "answer":
        value = _sum(question)
        if value is None:
            return "I am not sure.\nANSWER: unknown"
        return "I work it out step by step.\nANSWER: %s" % value

    if kind == "check_answer":
        final = prompts.final_answer(block)
        value = _sum(question)
        if final is None or (value is not None and not same_answer(final, value)):
            return "UNSUPPORTED"
        return "SUPPORTED"

    if kind == "merge_opinion":
        finals = [x for x in (prompts.final_answer(b) for b in f["blocks"]) if x is not None]
        best, best_count = None, 0
        for x in finals:
            count = sum(1 for y in finals if same_answer(x, y))
            if count > best_count:
                best, best_count = x, count
        return "Most answers agree.\nANSWER: %s" % (best if best is not None else "unknown")

    return "ANSWER: NOT FOUND"


class FakeModel:
    """A model for tests.

    fn(model, messages, max_tokens, seed, temperature) returns the reply text (or a whole
    Reply, to set the token counts). With no fn the built-in fake_reply is used. Every
    call is recorded in .calls.
    """

    def __init__(self, fn=None):
        self.fn = fn
        self.calls = []

    def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
        self.calls.append({"model": model, "messages": messages, "max_tokens": max_tokens,
                           "seed": seed, "temperature": temperature})
        if self.fn is None:
            out = fake_reply(messages)
        else:
            out = self.fn(model, messages, max_tokens, seed, temperature)
        if isinstance(out, Reply):
            return out
        return Reply(str(out), _prompt_tokens(messages), count_tokens(out))


# --- CachedModel ---

class CachedModel:
    """Keeps the replies of another model in an sqlite3 file, so a repeated call costs nothing."""

    def __init__(self, inner, path):
        self.inner = inner
        self.path = path
        self.hits = 0
        self.misses = 0
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        with self._lock:
            self._db.execute("CREATE TABLE IF NOT EXISTS replies (key TEXT PRIMARY KEY, "
                             "text TEXT, prompt_tokens INTEGER, completion_tokens INTEGER)")
            self._db.commit()

    @staticmethod
    def key(model, messages, max_tokens, seed, temperature):
        blob = json.dumps([model, messages, max_tokens, seed, temperature], sort_keys=True)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
        key = self.key(model, messages, max_tokens, seed, temperature)
        with self._lock:
            row = self._db.execute("SELECT text, prompt_tokens, completion_tokens FROM replies "
                                   "WHERE key = ?", (key,)).fetchone()
            if row is not None:
                self.hits += 1
                return Reply(row[0], row[1], row[2])
            self.misses += 1
        # The slow call runs outside the lock, so threads do not wait for one another.
        reply = self.inner.chat(model, messages, max_tokens=max_tokens, seed=seed,
                                temperature=temperature)
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO replies VALUES (?, ?, ?, ?)",
                             (key, reply.text, reply.prompt_tokens, reply.completion_tokens))
            self._db.commit()
        return reply

    def close(self):
        with self._lock:
            self._db.close()
