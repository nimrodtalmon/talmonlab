"""llm: a local language model on this server, with a small chat page.

Python standard library only. Two ports:
  - 127.0.0.1:5902   llama-server (llama.cpp), OpenAI-style API, for apps on this machine
                     only; it has no Caddy route, so it is not reachable from outside.
  - 127.0.0.1:<port> this script, at /llm/:
        /             the chat page (index.html)
        /status       plain-text status
        /api/info     model, machine and live numbers (no prompts, nothing private)
        /api/chat     chat, streamed; needs the access key (header X-Key)
The access key is read from llm-key.txt in a folder of the private pages
(C:\\sites\\privroot\\p\\*\\llm-key.txt); with no key file, /api/chat refuses everyone.
llama-server runs at below-normal priority on 24 of the 48 cores.
"""
import datetime
import glob
import http.server
import json
import os
import subprocess
import sys
import threading
import time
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
MAX_TOKENS = 2048
MAX_INPUT_CHARS = 48000
HERE = os.path.dirname(os.path.abspath(__file__))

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
    "privacy": "nothing leaves the server; chats are not stored",
}

state = {"phase": "starting", "server": None, "selftest": None, "last": None,
         "served": 0, "build": None, "notes": []}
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


def keys():
    out = set()
    for p in glob.glob(KEY_GLOB):
        try:
            k = open(p, encoding="utf-8").read().strip()
            if len(k) >= 16:
                out.add(k)
        except OSError:
            pass
    return out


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

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/status":
            self.send(200, status_text(), "text/plain; charset=utf-8")
        elif path == "/api/info":
            self.send(200, json.dumps(info()), "application/json")
        else:
            self.send(404, "not found\n", "text/plain")

    def do_POST(self):
        if self.path.split("?")[0] != "/api/chat":
            return self.send(404, "not found\n", "text/plain")
        k = keys()
        if not k or self.headers.get("X-Key", "") not in k:
            return self.send(403, json.dumps({"error": "access key needed"}), "application/json")
        try:
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(min(n, 2 * 2**20)).decode("utf-8"))
        except Exception:
            return self.send(400, json.dumps({"error": "bad request"}), "application/json")
        msgs = clean_messages(req.get("messages"))
        if not msgs:
            return self.send(400, json.dumps({"error": "no messages"}), "application/json")
        if not busy.acquire(timeout=1):
            return self.send(429, json.dumps({"error": "all slots are busy, try again soon"}),
                             "application/json")
        try:
            body = {"messages": msgs, "stream": True, "max_tokens": MAX_TOKENS,
                    "temperature": 0.7, "top_p": 0.9,
                    "chat_template_kwargs": {"enable_thinking": bool(req.get("think"))}}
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
            self.end_headers()
            t0, first = time.time(), None
            try:
                for line in up:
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
