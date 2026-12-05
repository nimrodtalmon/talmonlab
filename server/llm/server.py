"""llm: a local language model for the other apps on this server.

Python standard library only. Two ports:
  - 127.0.0.1:5902  llama-server (llama.cpp), OpenAI-style API, for apps on this machine
                    only; it has no Caddy route, so it is not reachable from outside.
  - 127.0.0.1:<port> this script: a public, read-only status page at /llm/ (model, health,
                    a self-test answer and its speed). It never forwards prompts.
Apps on the server call http://127.0.0.1:5902/v1/chat/completions.
Runs llama-server at below-normal priority on 24 of the 48 cores, so the other apps keep theirs.
"""
import datetime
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
LLM_ARGS = ["-t", "24", "-c", "32768", "-np", "4", "--host", "127.0.0.1", "--port", str(LLM_PORT)]

state = {"phase": "starting", "model": None, "server": None, "selftest": None, "notes": []}
lock = threading.Lock()
child = None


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
    dt = time.time() - t0
    text = r["choices"][0]["message"].get("content", "").strip()
    toks = r.get("usage", {}).get("completion_tokens")
    tim = r.get("timings", {})
    with lock:
        state["selftest"] = {"at": now(), "answer": text, "seconds": round(dt, 1),
                             "completion_tokens": toks,
                             "gen_tok_per_s": round(tim.get("predicted_per_second", 0), 1),
                             "prompt_tok_per_s": round(tim.get("prompt_per_second", 0), 1)}
    note("self-test done in %.1f s" % dt)


def keep_running():
    global child
    os.makedirs(DATA, exist_ok=True)
    while True:
        try:
            if not healthy():
                exe = ensure_binary()
                model = ensure_model()
                with lock:
                    state["model"] = "%s %s" % (MODEL_REPO, MODEL_QUANT)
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
        time.sleep(60)


def page():
    with lock:
        lines = ["llm on talmonlab  (%s)" % now(), "",
                 "phase:  " + state["phase"],
                 "model:  %s" % state["model"],
                 "server: %s  (127.0.0.1:%d, this machine only)" % (state["server"], LLM_PORT),
                 "flags:  " + " ".join(LLM_ARGS), ""]
        st = state["selftest"]
        if st:
            lines += ["== self-test (%s)" % st["at"],
                      "answer: " + st["answer"],
                      "took %s s, %s tokens, writing %s tok/s, reading %s tok/s" % (
                          st["seconds"], st["completion_tokens"], st["gen_tok_per_s"],
                          st["prompt_tok_per_s"]), ""]
        lines += ["== notes"] + state["notes"]
    return "\n".join(lines) + "\n"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = page().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5901
    threading.Thread(target=keep_running, daemon=True).start()
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
