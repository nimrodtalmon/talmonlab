"""llm: a local language model on this server, with a small chat page.

Python standard library only. Two ports:
  - 127.0.0.1:5902   llama-server (llama.cpp), OpenAI-style API, for apps on this machine
                     only; it has no Caddy route, so it is not reachable from outside.
  - 127.0.0.1:<port> this script, at /llm/:
        /             the chat page (index.html)
        /status       plain-text status
        /api/info     model, machine and live numbers (no prompts, nothing private)
        /api/me, /api/settings, /api/chats[/<id>], /api/chat   need a user's key (header X-Key)
        /help         what the settings do, and how to use the API
        /v1/models, /v1/chat/completions   OpenAI-compatible API for programs (Authorization:
                      Bearer <user's key>); requests wait for a free slot (up to API_WAIT_S)
Users: each line of llm-key.txt in a folder of the private pages
(C:\\sites\\privroot\\p\\*\\llm-key.txt) is "KEY NAME [PASSWORD-HASH]"; with no key file,
everyone is refused. POST /api/login {name, password} checks the hash (pbkdf2_sha256$rounds$salt$hex)
and returns the user's key; failed logins are slowed and limited per address.
Self sign-up: llm-signup.txt (private pages) holds one password hash shared by the lab. Signing in
with a new name and that password creates the account (users\\<name>\\account.json, with its key).
Per user, on this server only (D:\\bench-data\\users\\<name>): settings.json (their instructions,
added at the start of every conversation) and chats\\<id>.json.
llama-server runs at below-normal priority on 24 of the 48 cores.
"""
import datetime
import glob
import hashlib
import hmac
import http.server
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile

MODEL_REPO = "ggml-org/Qwen3.6-35B-A3B-GGUF"
MODEL_QUANT = "Q4_K_M"
DATA = "D:\\bench-data" if os.path.isdir("D:\\") else "C:\\sites\\llm-data"
LLM_PORT = 5902
SLOTS = 4
CTX_PER_SLOT = 16384
LLM_ARGS = ["-t", "24", "-c", str(SLOTS * CTX_PER_SLOT), "-np", str(SLOTS),
            "--host", "127.0.0.1", "--port", str(LLM_PORT)]
KEY_GLOB = "C:\\sites\\privroot\\p\\*\\llm-key.txt"
SIGNUP_GLOB = "C:\\sites\\privroot\\p\\*\\llm-signup.txt"  # the lab's shared password hash
MAX_TOKENS = 2048
MAX_INPUT_CHARS = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
USERS = os.path.join(DATA, "users")
MAX_PROMPT_CHARS = 8000
MODEL_ID = "qwen3.6-35b-a3b"
API_MAX_TOKENS = 4096
API_WAIT_S = 300
API_FIELDS = ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "max_tokens", "stop", "seed",
              "presence_penalty", "frequency_penalty", "stream", "stream_options", "response_format",
              "chat_template_kwargs")
# Sampling settings a user may tune in the web chat: name -> (default, low, high, integer?)
PARAMS = {"temperature": (0.7, 0.0, 2.0, False), "top_p": (0.9, 0.0, 1.0, False),
          "top_k": (40, 0, 200, True), "min_p": (0.05, 0.0, 1.0, False),
          "repeat_penalty": (1.0, 1.0, 2.0, False), "max_tokens": (MAX_TOKENS, 16, 4096, True),
          "seed": (-1, -1, 2**31 - 1, True)}


def clean_params(p):
    """Defaults, overridden by any valid value in p, each kept within its range."""
    out = {}
    for k, (d, lo, hi, integer) in PARAMS.items():
        v = p.get(k, d) if isinstance(p, dict) else d
        try:
            v = int(v) if integer else float(v)
        except (TypeError, ValueError):
            v = d
        out[k] = min(max(v, lo), hi)
    return out
ID_OK = re.compile(r"^[a-f0-9]{16}$")
NAME_OK = re.compile(r"[^A-Za-z0-9_-]")

MODEL_INFO = {
    "id": "qwen3.6-35b-a3b",
    "name": "Qwen3.6 35B-A3B",
    "maker": "Qwen (Alibaba), open weights, Apache 2.0",
    "params": "34.7B in total, about 3B active per token (mixture of experts)",
    "quant": "Q4_K_M, 4-bit, 19.1 GiB",
    "context": "%d tokens per conversation" % CTX_PER_SLOT,
}
MACHINE_INFO = {
    "host": "talmonlab.bgu.ac.il, at Ben-Gurion University",
    "box": "Lenovo ThinkSystem SR650",
    "cpu": "2 x Intel Xeon Gold 6248R, 48 cores (24 used)",
    "memory": "512 GB",
    "gpu": "none: runs on the CPUs",
    "engine": "llama.cpp (llama-server), below-normal priority",
    "privacy": "nothing leaves the server; your chats are kept on it, for you only",
}

state = {"phase": "starting", "server": None, "selftest": None, "last": None,
         "served": 0, "api_calls": 0, "build": None, "notes": []}
lock = threading.Lock()
child = None
busy = threading.Semaphore(SLOTS)


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def note(msg):
    with lock:
        state["notes"].append("%s  %s" % (now(), msg))
        state["notes"] = state["notes"][-40:]
    print(now(), msg, flush=True)


def set_phase(p):
    with lock:
        state["phase"] = p
    note("phase: " + p)


def get_json(url, data=None, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "talmonlab-llm",
                                               "Content-Type": "application/json"},
                                 data=json.dumps(data).encode("utf-8") if data is not None else None)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def download(url, path):
    have = os.path.getsize(path) if os.path.exists(path) else 0
    req = urllib.request.Request(url, headers={"User-Agent": "talmonlab-llm"})
    if have:
        req.add_header("Range", "bytes=%d-" % have)
    with urllib.request.urlopen(req, timeout=120) as r:
        if have and r.status != 206:
            have = 0
        with open(path, "ab" if have else "wb") as f:
            while True:
                buf = r.read(8 * 2**20)
                if not buf:
                    break
                f.write(buf)


def find(dirname, filename):
    for root, _, files in os.walk(dirname):
        if filename in files:
            return os.path.join(root, filename)
    return None


def ensure_binary():
    bindir = os.path.join(DATA, "llama")
    exe = find(bindir, "llama-server.exe")
    if exe:
        return exe
    set_phase("downloading llama.cpp")
    for r in get_json("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30"):
        for a in r.get("assets", []):
            n = a["name"].lower()
            if "win" in n and "cpu" in n and "x64" in n and n.endswith(".zip"):
                z = os.path.join(DATA, a["name"])
                download(a["browser_download_url"], z)
                zipfile.ZipFile(z).extractall(bindir)
                note("llama.cpp " + r["tag_name"])
                return find(bindir, "llama-server.exe")
    raise RuntimeError("no Windows CPU x64 build in the last 30 llama.cpp releases")


def ensure_model():
    mdir = os.path.join(DATA, "models")
    os.makedirs(mdir, exist_ok=True)
    have = sorted(f for f in os.listdir(mdir) if MODEL_QUANT in f and f.endswith(".gguf"))
    if have:
        return os.path.join(mdir, have[0])
    info = get_json("https://huggingface.co/api/models/" + MODEL_REPO)
    files = sorted(s["rfilename"] for s in info["siblings"]
                   if MODEL_QUANT in s["rfilename"] and s["rfilename"].endswith(".gguf")
                   and "mmproj" not in s["rfilename"])
    for fn in files:
        path = os.path.join(mdir, os.path.basename(fn))
        if not os.path.exists(path):
            set_phase("downloading " + fn)
            download("https://huggingface.co/%s/resolve/main/%s" % (MODEL_REPO, fn), path)
    return os.path.join(mdir, os.path.basename(files[0]))


def healthy():
    try:
        return get_json("http://127.0.0.1:%d/health" % LLM_PORT, timeout=5).get("status") == "ok"
    except Exception:
        return False


def selftest():
    t0 = time.time()
    r = get_json("http://127.0.0.1:%d/v1/chat/completions" % LLM_PORT, {
        "messages": [{"role": "user", "content": "In one short sentence: what is a cooperative?"}],
        "max_tokens": 80, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False}}, timeout=300)
    tim = r.get("timings", {})
    with lock:
        state["selftest"] = {"at": now(), "answer": r["choices"][0]["message"].get("content", "").strip(),
                             "seconds": round(time.time() - t0, 1),
                             "gen_tok_per_s": round(tim.get("predicted_per_second", 0), 1),
                             "prompt_tok_per_s": round(tim.get("prompt_per_second", 0), 1)}
    note("self-test done")


def keep_running():
    global child
    os.makedirs(DATA, exist_ok=True)
    # A llama-server left over from an earlier run of this script may have other flags.
    subprocess.run(["taskkill", "/IM", "llama-server.exe", "/F"], capture_output=True)
    time.sleep(3)
    for z in glob.glob(os.path.join(DATA, "llama-b*-bin-win-cpu-x64.zip")):
        with lock:
            state["build"] = os.path.basename(z).split("-bin-")[0].replace("llama-", "llama.cpp ")
    while True:
        try:
            if not healthy():
                exe = ensure_binary()
                model = ensure_model()
                if child is None or child.poll() is not None:
                    set_phase("starting llama-server")
                    flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
                    log = open(os.path.join(DATA, "llama-server.log"), "ab")
                    child = subprocess.Popen([exe, "-m", model] + LLM_ARGS, stdout=log,
                                             stderr=subprocess.STDOUT, creationflags=flags)
                for _ in range(120):
                    if healthy():
                        break
                    time.sleep(5)
                if healthy():
                    set_phase("serving on 127.0.0.1:%d" % LLM_PORT)
                    selftest()
                else:
                    set_phase("llama-server did not become healthy; retrying")
            with lock:
                state["server"] = "healthy" if healthy() else "down"
        except Exception as e:
            note("error: %r" % (e,))
        time.sleep(30)


def accounts():
    """[(key, name, password_hash or None)] from every llm-key.txt line "KEY NAME [HASH]"."""
    out = []
    for p in glob.glob(KEY_GLOB):
        try:
            for line in open(p, encoding="utf-8"):
                parts = line.split()
                if parts and len(parts[0]) >= 16:
                    name = NAME_OK.sub("", parts[1] if len(parts) > 1 else "owner")[:40] or "owner"
                    out.append((parts[0], name, parts[2] if len(parts) > 2 else None))
        except OSError:
            pass
    return out


SIGNUP_NAME = re.compile(r"^[a-z][a-z0-9_-]{1,29}$")


def signup_hash():
    for p in glob.glob(SIGNUP_GLOB):
        try:
            h = open(p, encoding="utf-8").read().split()
            if h:
                return h[0]
        except OSError:
            pass
    return None


def made_accounts():
    """[(key, name)] of accounts made by self sign-up."""
    out = []
    for p in glob.glob(os.path.join(USERS, "*", "account.json")):
        a = read_json(p, None)
        if a and a.get("key") and a.get("name"):
            out.append((a["key"], a["name"]))
    return out


def keys():
    """key -> user name."""
    d = {k: n for k, n in made_accounts()}
    d.update({k: n for k, n, _ in accounts()})
    return d


def password_ok(stored, password):
    try:
        algo, rounds, salt, hexd = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        got = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(got.hex(), hexd)
    except Exception:
        return False


fails = {}  # address -> [times of failed logins]
MAX_FAILS = 10
FAIL_WINDOW_S = 600


def udir(name, *more):
    d = os.path.join(USERS, name, *more)
    os.makedirs(d, exist_ok=True)
    return d


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def settings(name):
    return read_json(os.path.join(udir(name), "settings.json"), {"system_prompt": ""})


def chat_list(name):
    out = []
    for fn in os.listdir(udir(name, "chats")):
        if fn.endswith(".json"):
            c = read_json(os.path.join(udir(name, "chats"), fn), None)
            if c:
                out.append({"id": c["id"], "title": c.get("title", ""), "updated": c.get("updated", "")})
    return sorted(out, key=lambda c: c["updated"], reverse=True)


def save_chat(name, cid, msgs):
    path = os.path.join(udir(name, "chats"), cid + ".json")
    c = read_json(path, None) or {"id": cid, "created": now()}
    first = next((m["content"] for m in msgs if m["role"] == "user"), "")
    c.update({"title": " ".join(first.split())[:60] or "Untitled", "updated": now(), "messages": msgs})
    write_json(path, c)


def live():
    out = {"server": state["server"], "slots_total": SLOTS, "slots_busy": None}
    try:
        slots = get_json("http://127.0.0.1:%d/slots" % LLM_PORT, timeout=3)
        out["slots_busy"] = sum(1 for s in slots if s.get("is_processing"))
    except Exception:
        pass
    return out


def info():
    with lock:
        return {"model": MODEL_INFO, "machine": dict(MACHINE_INFO, build=state["build"]),
                "live": live(), "last": state["last"], "served": state["served"],
                "api": {"base_url": "https://talmonlab.bgu.ac.il/llm/v1", "model": MODEL_ID,
                        "calls": state["api_calls"], "max_tokens": API_MAX_TOKENS,
                        "parallel": SLOTS},
                "selftest": state["selftest"], "time": now()}


def status_text():
    with lock:
        lines = ["llm on talmonlab  (%s)" % now(), "",
                 "phase:  " + state["phase"],
                 "model:  %s %s" % (MODEL_REPO, MODEL_QUANT),
                 "server: %s  (127.0.0.1:%d, this machine only)" % (state["server"], LLM_PORT),
                 "flags:  " + " ".join(LLM_ARGS),
                 "chats served since start: %d" % state["served"], ""]
        st = state["selftest"]
        if st:
            lines += ["== self-test (%s)" % st["at"], "answer: " + st["answer"],
                      "took %s s, writing %s tok/s, reading %s tok/s" % (
                          st["seconds"], st["gen_tok_per_s"], st["prompt_tok_per_s"]), ""]
        lines += ["== notes"] + state["notes"]
    return "\n".join(lines) + "\n"


def clean_messages(msgs):
    out = []
    for m in msgs if isinstance(msgs, list) else []:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant", "system") \
                and isinstance(m.get("content"), str):
            out.append({"role": m["role"], "content": m["content"]})
    while out and sum(len(m["content"]) for m in out) > MAX_INPUT_CHARS and len(out) > 1:
        out.pop(0)
    while out and out[0]["role"] == "assistant":
        out.pop(0)
    return out


class Handler(http.server.BaseHTTPRequestHandler):
    def send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def jsend(self, code, obj):
        self.send(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def user(self):
        k = self.headers.get("X-Key", "")
        auth = self.headers.get("Authorization", "")
        if not k and auth.lower().startswith("bearer "):
            k = auth[7:].strip()
        return keys().get(k)

    def oai_error(self, code, message, etype):
        return self.jsend(code, {"error": {"message": message, "type": etype, "code": etype}})

    def body_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(min(n, 2 * 2**20)).decode("utf-8") or "{}")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if path in ("/help", "/help/"):
            with open(os.path.join(HERE, "help.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if path == "/status":
            return self.send(200, status_text(), "text/plain; charset=utf-8")
        if path == "/api/info":
            return self.jsend(200, info())
        if path == "/v1/models":
            if not self.user():
                return self.oai_error(401, "Invalid or missing API key.", "invalid_api_key")
            return self.jsend(200, {"object": "list", "data": [
                {"id": MODEL_ID, "object": "model", "created": 0, "owned_by": "talmonlab"}]})
        if not path.startswith("/api/"):
            return self.send(404, "not found\n", "text/plain")
        name = self.user()
        if not name:
            return self.jsend(403, {"error": "sign in needed"})
        if path == "/api/me":
            s = settings(name)
            return self.jsend(200, {"name": name, "system_prompt": s.get("system_prompt", ""),
                                    "params": clean_params(s.get("params")),
                                    "defaults": clean_params({})})
        if path == "/api/chats":
            return self.jsend(200, chat_list(name))
        if path.startswith("/api/chats/") and ID_OK.match(path[11:]):
            c = read_json(os.path.join(udir(name, "chats"), path[11:] + ".json"), None)
            return self.jsend(200, c) if c else self.jsend(404, {"error": "no such chat"})
        return self.send(404, "not found\n", "text/plain")

    def do_DELETE(self):
        path = self.path.split("?")[0]
        name = self.user()
        if not name:
            return self.jsend(403, {"error": "sign in needed"})
        if path.startswith("/api/chats/") and ID_OK.match(path[11:]):
            p = os.path.join(udir(name, "chats"), path[11:] + ".json")
            if os.path.exists(p):
                os.remove(p)
            return self.jsend(200, {"ok": True})
        return self.send(404, "not found\n", "text/plain")

    def login(self):
        addr = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
        nowt = time.time()
        with lock:
            recent = [x for x in fails.get(addr, []) if nowt - x < FAIL_WINDOW_S]
            fails[addr] = recent
        if len(recent) >= MAX_FAILS:
            return self.jsend(429, {"error": "too many tries; wait ten minutes"})
        try:
            req = self.body_json()
            who, pw = str(req.get("name", "")).strip().lower(), str(req.get("password", ""))
        except Exception:
            return self.jsend(400, {"error": "bad request"})
        listed = accounts()
        for k, n, h in listed:
            if n.lower() == who:
                if h and password_ok(h, pw):
                    return self.jsend(200, {"key": k, "name": n})
                break
        else:
            shared = signup_hash()
            if shared and password_ok(shared, pw):
                for k, n in made_accounts():
                    if n == who:
                        return self.jsend(200, {"key": k, "name": n})
                if SIGNUP_NAME.match(who):
                    k = secrets.token_urlsafe(24)
                    with lock:
                        write_json(os.path.join(udir(who), "account.json"),
                                   {"name": who, "key": k, "created": now()})
                    note("new account: " + who)
                    return self.jsend(200, {"key": k, "name": who, "new": True})
                return self.jsend(400, {"error": "a name is 2 to 30 letters, digits, - or _, starting with a letter"})
        with lock:
            fails.setdefault(addr, []).append(nowt)
        time.sleep(1)
        return self.jsend(403, {"error": "wrong name or password"})

    def api_chat(self):
        name = self.user()
        if not name:
            return self.oai_error(401, "Invalid or missing API key.", "invalid_api_key")
        try:
            req = self.body_json()
        except Exception:
            return self.oai_error(400, "The body is not valid JSON.", "invalid_request_error")
        if req.get("model") not in (None, MODEL_ID):
            return self.oai_error(404, "Unknown model; use %s." % MODEL_ID, "model_not_found")
        msgs = [{"role": m["role"], "content": m["content"]} for m in (req.get("messages") or [])
                if isinstance(m, dict) and m.get("role") in ("system", "user", "assistant")
                and isinstance(m.get("content"), str)]
        if not msgs:
            return self.oai_error(400, "messages must be a non-empty list of {role, content}.",
                                  "invalid_request_error")
        body = {k: req[k] for k in API_FIELDS if k in req}
        body["messages"] = msgs
        mt = req.get("max_completion_tokens", body.get("max_tokens"))
        body["max_tokens"] = min(int(mt), API_MAX_TOKENS) if isinstance(mt, int) and mt > 0 else 1024
        if "think" in req and "chat_template_kwargs" not in req:
            body["chat_template_kwargs"] = {"enable_thinking": bool(req["think"])}
        body.setdefault("chat_template_kwargs", {"enable_thinking": False})
        stream = bool(body.get("stream"))
        if not busy.acquire(timeout=API_WAIT_S):
            return self.oai_error(429, "The model is busy; try again soon.", "rate_limit_exceeded")
        try:
            try:
                up = urllib.request.urlopen(urllib.request.Request(
                    "http://127.0.0.1:%d/v1/chat/completions" % LLM_PORT,
                    data=json.dumps(body).encode("utf-8"),
                    headers={"Content-Type": "application/json"}), timeout=900)
            except urllib.error.HTTPError as e:
                return self.oai_error(e.code, "The model refused the request: %s" % e.read()[:300].decode(
                    "utf-8", "replace"), "upstream_error")
            except Exception as e:
                note("api error: %r" % (e,))
                return self.oai_error(502, "The model did not answer.", "upstream_error")
            with lock:
                state["api_calls"] += 1
            if not stream:
                r = json.loads(up.read().decode("utf-8"))
                up.close()
                r["model"] = MODEL_ID
                return self.jsend(200, r)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            try:
                for line in up:
                    if line.startswith(b"data:") and b'"model"' in line:
                        try:
                            o = json.loads(line[5:].decode("utf-8"))
                            o["model"] = MODEL_ID
                            line = ("data: " + json.dumps(o, ensure_ascii=False) + "\n").encode("utf-8")
                        except Exception:
                            pass
                    self.wfile.write(line)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                up.close()
        finally:
            busy.release()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/v1/chat/completions":
            return self.api_chat()
        if path == "/api/login":
            return self.login()
        name = self.user()
        if not name:
            return self.jsend(403, {"error": "sign in needed"})
        try:
            req = self.body_json()
        except Exception:
            return self.jsend(400, {"error": "bad request"})
        if path == "/api/settings":
            s = settings(name)
            if "system_prompt" in req:
                if not isinstance(req["system_prompt"], str):
                    return self.jsend(400, {"error": "bad request"})
                s["system_prompt"] = req["system_prompt"][:MAX_PROMPT_CHARS]
            if "params" in req:
                s["params"] = clean_params(req["params"])
            write_json(os.path.join(udir(name), "settings.json"), s)
            return self.jsend(200, {"ok": True, "params": clean_params(s.get("params"))})
        if path != "/api/chat":
            return self.send(404, "not found\n", "text/plain")
        cid = req.get("chat_id") if isinstance(req.get("chat_id"), str) and ID_OK.match(req.get("chat_id")) \
            else secrets.token_hex(8)
        full = [{"role": m["role"], "content": m["content"]} for m in (req.get("messages") or [])
                if isinstance(m, dict) and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str)]
        msgs = clean_messages(full)
        if not msgs:
            return self.jsend(400, {"error": "no messages"})
        if not busy.acquire(timeout=30):
            return self.jsend(429, {"error": "all slots are busy, try again soon"})
        try:
            s = settings(name)
            sp = s.get("system_prompt", "").strip()
            sent = ([{"role": "system", "content": sp}] if sp else []) + msgs
            pr = clean_params(s.get("params"))
            body = dict(pr, messages=sent, stream=True,
                        chat_template_kwargs={"enable_thinking": bool(req.get("think"))})
            if body["seed"] < 0:
                del body["seed"]
            try:
                up = urllib.request.urlopen(urllib.request.Request(
                    "http://127.0.0.1:%d/v1/chat/completions" % LLM_PORT,
                    data=json.dumps(body).encode("utf-8"),
                    headers={"Content-Type": "application/json"}), timeout=600)
            except Exception as e:
                note("chat error: %r" % (e,))
                return self.send(502, json.dumps({"error": "the model did not answer"}),
                                 "application/json")
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("X-Chat-Id", cid)
            self.end_headers()
            t0, first, answer = time.time(), None, []
            try:
                for line in up:
                    if line.startswith(b"data:") and b'"content"' in line:
                        try:
                            d = json.loads(line[5:].decode("utf-8"))["choices"][0]["delta"].get("content")
                            if d:
                                answer.append(d)
                        except Exception:
                            pass
                    if first is None and line.startswith(b"data:"):
                        first = time.time() - t0
                    if b'"timings"' in line:
                        try:
                            tim = json.loads(line[5:].decode("utf-8")).get("timings", {})
                            with lock:
                                state["last"] = {
                                    "at": now(), "prompt_tokens": tim.get("prompt_n"),
                                    "prompt_tok_per_s": round(tim.get("prompt_per_second") or 0, 1),
                                    "answer_tokens": tim.get("predicted_n"),
                                    "answer_tok_per_s": round(tim.get("predicted_per_second") or 0, 1),
                                    "first_token_s": round(first or 0, 2),
                                    "total_s": round(time.time() - t0, 1)}
                        except Exception:
                            pass
                    self.wfile.write(line)
                    self.wfile.flush()
                with lock:
                    state["served"] += 1
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                up.close()
                if answer:
                    full.append({"role": "assistant", "content": "".join(answer)})
                try:
                    save_chat(name, cid, full)
                except Exception as e:
                    note("save error: %r" % (e,))
        except Exception as e:
            note("chat error: %r" % (e,))
        finally:
            busy.release()

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5901
    threading.Thread(target=keep_running, daemon=True).start()
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
