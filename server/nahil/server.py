"""Nahil, stage 0: the swarm in a box. See DESIGN.md.

Python standard library only. Run:  python server.py 6201
Environment: DATA (folder for jobs, results, model files, cache; default ./data),
             NAHIL_FAKE=1 (no llama-server: the core's FakeModel answers, any key signs in),
             NAHIL_LLM_APP (where the accounts app listens; default http://127.0.0.1:5901).

Ports, all on 127.0.0.1:
  <port>      this script, at /nahil/ (the proxy strips the prefix):
      /                       the page (index.html)
      /status                 plain-text status
      /api/state              phones, models' phases, presets, queue (no key needed)
      /api/tournament         the tournament's progress and saved results (no key needed;
                              ?full=1 adds the record of every single job)
      /api/me, /api/jobs, /api/job/<id>, /api/ask, /api/job/<id>/stop, /api/warm
                              need a member's key (header X-Key: an account of the llm app)
      /api/feedback (POST)    the member who asked a job says once whether its answer is right
      /api/tournament/start, /api/tournament/stop, /api/feedback (GET)
      /api/tournament/queue   several runs one after another ({"runs": [start requests]})
      /api/tournament/saved   the kept results of every finished run (?name= for one)
                              the owner, and agents with the tournament right
  <port>+1..3  one llama-server per phone-size model. Nothing is downloaded or started at
               boot: the first job, tournament or api/warm does it, and all are stopped
               after IDLE_S without a model call.

One job runs at a time. The next one is the oldest waiting job of the member who has
received the least work so far (equal shares). A tournament runs in the background and
lets members' jobs go first between its own jobs.
"""
import dataclasses
import hashlib
import datetime
import importlib
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)  # the package "nahil" sits beside this file
DATA = os.environ.get("DATA") or os.path.join(HERE, "data")
FAKE = os.environ.get("NAHIL_FAKE") == "1"
JOBS_DIR = os.path.join(DATA, "jobs")
MEMBERS_PATH = os.path.join(DATA, "members.json")
TOUR_PATH = os.path.join(DATA, "tournament.json")
TOUR_SAVED = os.path.join(DATA, "tournaments")   # a copy of every finished run's results
MAX_TOUR_QUEUE = 12
TOUR_WORKERS = int(os.environ.get("NAHIL_TOUR_WORKERS", "6"))  # tournament tasks run side by side
CACHE_PATH = os.path.join(DATA, "cache.db")
FEEDBACK_PATH = os.path.join(DATA, "feedback.jsonl")  # one line per job whose asker judged it

# The lab's accounts live in the llm app on this machine (NAHIL_LLM_APP: another address, for tests).
LLM_APP = os.environ.get("NAHIL_LLM_APP") or "http://127.0.0.1:5901"
OWNER = "Nimrod"                    # the llm app gives this name only to its owner's key
AUTH_CACHE_S = 300
IDLE_S = 1800                       # stop the model servers after this long without a call
EXE = "llama-server.exe" if os.name == "nt" else "llama-server"
# Where llama-server may be: the llm app's copy first, then ours.
LLAMA_DIRS = ["D:\\bench-data\\llama", "C:\\sites\\llm-data\\llama", os.path.join(DATA, "llama")]
LLAMA_ARGS = ["-t", "12", "-np", "4", "-c", "32768", "--host", "127.0.0.1"]
AGENT = "model-downloader"          # sent to GitHub and Hugging Face; says nothing about us

MAX_QUESTION = 2000
MAX_DOCS = 40
MAX_DOC_CHARS = 60000
MAX_WAITING = 20                    # waiting jobs per member
MAX_BODY = 2 * 2**20
MAX_READ, MAX_OPINION = 60, 80      # tasks in one tournament
MAX_TOUR_PHONES = 120          # phones in a tournament with its own list of phones
MAX_TOUR_SEEDS = 6             # sets of tasks in one run
KEEP_JOBS = 200                     # finished jobs kept in memory (all stay on disk)
JOB_ID = re.compile(r"^[a-f0-9]{12}$")
FINAL = ("done", "stopped", "deadline", "failed")

# A copy of DESIGN.md's table, used only while nahil/phones.py is missing.
LOCAL_MODELS = {
    "qwen3.5-0.8b": {"repo": "ggml-org/Qwen3.5-0.8B-GGUF", "quant": "Q4_0", "class": "weak",
                     "decode_tps": 20.0, "prefill_tps": 150.0},
    "gemma-4-e2b": {"repo": "ggml-org/gemma-4-E2B-it-GGUF", "quant": "Q4_0", "class": "mid",
                    "decode_tps": 30.0, "prefill_tps": 250.0},
    "qwen3.5-4b": {"repo": "ggml-org/Qwen3.5-4B-GGUF", "quant": "Q4_K_M", "class": "strong",
                   "decode_tps": 12.0, "prefill_tps": 100.0},
}

lock = threading.RLock()            # guards everything below
wake = threading.Event()            # set when the runner should look at the queue
state = {"port": 0, "hold": False, "last_error": None, "notes": [], "seq": 0, "run_no": 0,
         "last_call": 0.0, "warm_thread": None, "warm_at": 0.0, "running": None}
servers = {}                        # model id -> {port, repo, quant, class, phase, child, file}
jobs = {}                           # job id -> job record (see new_job), in order of arrival
work = {}                           # member -> work_s of their finished jobs
auth = {}                           # key -> (name or None, time checked)
feedback = {}                       # job id -> right (true or false), as in feedback.jsonl
tour = {"running": False, "stop": False, "done": 0, "total": 0, "row": None, "error": None,
        "started": None, "ended": None, "label": "run"}
tour_queue = []                     # requests for runs still to start, in order
gate = threading.Condition()        # members' jobs and tournament jobs never run together
gate_state = {"member": False, "tour": 0}
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # this machine: no proxy


class Refuse(Exception):
    """A request we answer with an error code and a short message."""
    def __init__(self, code, msg):
        Exception.__init__(self, msg)
        self.code, self.msg = code, msg


# ---------------------------------------------------------------- small helpers
def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def note(msg):
    with lock:
        state["notes"].append("%s  %s" % (now(), msg))
        state["notes"] = state["notes"][-40:]
    # ASCII only: the server's log may not take other letters
    print(("%s %s" % (now(), msg)).encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def error(msg):
    with lock:
        state["last_error"] = "%s  %s" % (now(), msg)
    note("error: " + msg)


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


def get_json(url, headers=None, timeout=60, local=False):
    req = urllib.request.Request(url, headers=dict({"User-Agent": AGENT}, **(headers or {})))
    with (LOCAL.open if local else urllib.request.urlopen)(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def core(name):
    """A module of the nahil package, or None while it is missing or broken."""
    try:
        return importlib.import_module("nahil." + name)
    except Exception as e:
        with lock:
            state["last_error"] = "%s  nahil.%s: %r" % (now(), name, e)
        return None


def plain(obj):
    """A dataclass or anything else, as JSON-ready data."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return dataclasses.asdict(obj)
    return obj


# ---------------------------------------------------------------- the core's tables
def model_table():
    """model id -> {repo, quant, class, decode_tps, prefill_tps}, from nahil.phones.MODELS."""
    m = core("phones")
    table = getattr(m, "MODELS", None) if m else None
    if not isinstance(table, dict) or not table:
        return {k: dict(v) for k, v in LOCAL_MODELS.items()}
    out = {}
    for mid, v in table.items():
        v = plain(v)
        if not isinstance(v, dict):  # a tuple: repo, quant, class, decode, prefill
            v = dict(zip(("repo", "quant", "class", "decode_tps", "prefill_tps"), v))
        out[mid] = {"repo": v.get("repo"), "quant": v.get("quant"),
                    "class": v.get("class") or v.get("cls") or v.get("klass") or "mid",
                    "decode_tps": v.get("decode_tps", v.get("decode")),
                    "prefill_tps": v.get("prefill_tps", v.get("prefill"))}
    return out


def population():
    """The six simulated phones of stage 0."""
    m = core("phones")
    if m and hasattr(m, "default_population"):
        return list(m.default_population())
    from nahil.types import Phone  # the core is missing: the same population from our copy
    out = []
    for i, mid in enumerate(["qwen3.5-0.8b"] * 2 + ["gemma-4-e2b"] * 3 + ["qwen3.5-4b"]):
        v = LOCAL_MODELS[mid]
        out.append(Phone(id="p%d" % (i + 1), owner="m%d" % (i + 1), model=mid,
                         decode_tps=v["decode_tps"], prefill_tps=v["prefill_tps"],
                         strength={"weak": 1, "mid": 2, "strong": 3}[v["class"]]))
    return out


def phone_view(p, table=None):
    table = table or model_table()
    on = p.online is None or any(a <= 0 < b for a, b in p.online)
    return {"id": p.id, "owner": p.owner, "model": p.model,
            "class": (table.get(p.model) or {}).get("class", "mid"),
            "decode_tps": p.decode_tps, "prefill_tps": p.prefill_tps,
            "strength": p.strength, "online": on}


def presets():
    """name -> Constitution, in the core's order ({} while the core is missing)."""
    m = core("constitution")
    p = getattr(m, "PRESETS", None) if m else None
    if isinstance(p, dict):
        p = list(p.values())
    out = {}
    for c in p or []:
        if isinstance(c, dict):
            c = m.from_dict(c)
        out[c.name] = c
    return out


def preset_views():
    m = core("constitution")
    out = []
    for name, c in presets().items():
        try:
            text = m.describe(c)
        except Exception:
            text = None
        try:
            fields = m.to_dict(c)
        except Exception:
            fields = plain(c)
        out.append({"name": name, "describe": text, "fields": fields})
    return out


# ---------------------------------------------------------------- phone-size model servers
def init_servers(port):
    """One entry per model; ports follow the order of the models' table."""
    for i, (mid, v) in enumerate(model_table().items()):
        done = os.path.exists(os.path.join(DATA, "models", mid, "complete.txt"))
        servers[mid] = {"port": port + 1 + i, "repo": v["repo"], "quant": v["quant"],
                        "class": v["class"], "child": None, "file": None,
                        "phase": "ready" if FAKE else "asleep" if done else "not downloaded"}


def set_phase(mid, p):
    with lock:
        old = servers[mid]["phase"]
        servers[mid]["phase"] = p
    if old.split("%")[0].rsplit(" ", 1)[0] != p.split("%")[0].rsplit(" ", 1)[0]:
        note("%s: %s" % (mid, p))  # not for every per cent of a download


def healthy(port):
    try:
        return get_json("http://127.0.0.1:%d/health" % port, timeout=5, local=True).get("status") == "ok"
    except Exception:
        return False


def download(url, path, progress=None):
    """Fetch url into path, going on from a partial file. progress gets whole per cents."""
    have = os.path.getsize(path) if os.path.exists(path) else 0
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    if have:
        req.add_header("Range", "bytes=%d-" % have)
    try:
        r = urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        if e.code == 416 and have:  # nothing left to fetch: the file is complete
            return
        raise
    with r:
        if have and r.status != 206:
            have = 0
        total = have + int(r.headers.get("Content-Length") or 0)
        got, last = have, -1
        with open(path, "ab" if have else "wb") as f:
            while True:
                buf = r.read(4 * 2**20)
                if not buf:
                    break
                f.write(buf)
                got += len(buf)
                pc = 100 * got // total if total else 0
                if progress and pc != last:
                    progress(pc)
                    last = pc


def find(dirname, filename):
    for root, _, files in os.walk(dirname):
        if filename in files:
            return os.path.join(root, filename)
    return None


def ensure_binary():
    """The path of llama-server: the llm app's copy, ours, or a fresh download (Windows)."""
    for d in LLAMA_DIRS:
        exe = find(d, EXE)
        if exe:
            return exe
    if os.name != "nt":
        raise RuntimeError("no %s under %s; put one there" % (EXE, LLAMA_DIRS[-1]))
    bindir = LLAMA_DIRS[-1]
    os.makedirs(bindir, exist_ok=True)
    for r in get_json("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30"):
        for a in r.get("assets", []):
            n = a["name"].lower()
            if "win" in n and "cpu" in n and "x64" in n and n.endswith(".zip"):
                z = os.path.join(DATA, a["name"])
                download(a["browser_download_url"], z)
                zipfile.ZipFile(z).extractall(bindir)
                note("llama.cpp " + r["tag_name"])
                return find(bindir, EXE)
    raise RuntimeError("no Windows CPU x64 build in the last 30 llama.cpp releases")


def model_files(names, quant):
    """The GGUF files of the model itself among a repository's files, the one to load first.
    A repository also holds helper files with the same quant in their names (mmproj-...,
    mtp-...): the model is the file with the shortest name, or all the parts of a split one."""
    hits = sorted(n for n in names if quant.lower() in n.lower() and n.endswith(".gguf")
                  and "mmproj" not in n.lower())
    whole = [n for n in hits if not re.search(r"-\d{5}-of-\d{5}\.gguf$", n)]
    return [min(whole, key=len)] if whole else hits


def ensure_model(mid):
    """The model's GGUF file in DATA/models/<id>/; complete.txt marks a finished download."""
    s = servers[mid]
    mdir = os.path.join(DATA, "models", mid)
    os.makedirs(mdir, exist_ok=True)
    done = os.path.join(mdir, "complete.txt")
    have = model_files(os.listdir(mdir), s["quant"])
    if have and os.path.exists(done):
        return os.path.join(mdir, have[0])
    info = get_json("https://huggingface.co/api/models/" + s["repo"])
    files = model_files([x["rfilename"] for x in info["siblings"]], s["quant"])
    if not files:
        raise RuntimeError("no %s GGUF in %s" % (s["quant"], s["repo"]))
    for fn in files:
        base = os.path.basename(fn)
        set_phase(mid, "downloading %s 0%%" % base)
        download("https://huggingface.co/%s/resolve/main/%s" % (s["repo"], fn),
                 os.path.join(mdir, base),
                 lambda pc, base=base: set_phase(mid, "downloading %s %d%%" % (base, pc)))
    with open(done, "w", encoding="utf-8") as f:
        f.write(now() + "\n")
    return os.path.join(mdir, os.path.basename(files[0]))


def pid_path(mid):
    return os.path.join(DATA, "llama-%s.pid" % mid)


def start_server(mid, exe):
    s = servers[mid]
    flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
    log = open(os.path.join(DATA, "llama-%s.log" % mid), "ab")
    child = subprocess.Popen([exe, "-m", s["file"]] + LLAMA_ARGS + ["--port", str(s["port"])],
                             stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
    with lock:
        s["child"] = child
    with open(pid_path(mid), "w", encoding="utf-8") as f:
        f.write(str(child.pid))


def kill_leftover(mid):
    """Stop a llama-server that an earlier run of this script left on our port. Only the
    process named in our own pid file, and only if it is a llama-server."""
    path = pid_path(mid)
    try:
        with open(path, encoding="utf-8") as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/FI", "PID eq %d" % pid,
                            "/FI", "IMAGENAME eq " + EXE], capture_output=True)
        else:
            with open("/proc/%d/cmdline" % pid, "rb") as f:
                if b"llama-server" in f.read():
                    os.kill(pid, signal.SIGTERM)
    except OSError:
        pass
    try:
        os.remove(path)
    except OSError:
        pass


def warm():
    """Download and start the model servers in the background, unless that is under way.
    After a try, the next one starts no sooner than a minute later."""
    if FAKE:
        return
    with lock:
        t = state["warm_thread"]
        if (t and t.is_alive()) or time.time() - state["warm_at"] < 60:
            return
        state["warm_at"] = time.time()
        t = state["warm_thread"] = threading.Thread(target=warm_run, daemon=True)
    t.start()


def warm_run():
    state["last_call"] = time.time()
    try:
        exe = ensure_binary()
    except Exception as e:
        for mid in servers:
            set_phase(mid, "failed: llama-server: %s" % str(e)[:200])
        return error("llama-server: %r" % (e,))
    for mid, s in servers.items():
        try:
            c = s["child"]
            if c is not None and c.poll() is None and healthy(s["port"]):
                set_phase(mid, "ready")
                continue
            s["file"] = ensure_model(mid)
            set_phase(mid, "starting")
            if healthy(s["port"]):  # something of ours from an earlier run holds the port
                kill_leftover(mid)
                for _ in range(40):
                    if not healthy(s["port"]):
                        break
                    time.sleep(0.25)
                else:
                    raise RuntimeError("port %d is held by another program" % s["port"])
            start_server(mid, exe)
            for i in range(320):  # about ten minutes
                if healthy(s["port"]):
                    break
                if s["child"].poll() is not None:
                    raise RuntimeError("llama-server stopped; see llama-%s.log" % mid)
                time.sleep(0.5 if i < 20 else 2)
            else:
                raise RuntimeError("llama-server did not become healthy")
            set_phase(mid, "ready")
        except Exception as e:
            set_phase(mid, "failed: %s" % str(e)[:200])
            error("%s: %r" % (mid, e))
    state["last_call"] = time.time()


def models_ready():
    """True when all model servers are up. A server that died is marked asleep."""
    if FAKE:
        return True
    ok = True
    with lock:
        for s in servers.values():
            c = s["child"]
            if s["phase"] == "ready" and (c is None or c.poll() is not None):
                s["phase"], s["child"] = "asleep", None
            ok = ok and s["phase"] == "ready"
    return ok


def stop_models():
    for mid, s in servers.items():
        with lock:
            c, s["child"] = s["child"], None
        if c is not None:
            try:
                c.terminate()
                c.wait(30)
            except Exception:
                pass
            try:
                os.remove(pid_path(mid))
            except OSError:
                pass
            set_phase(mid, "asleep")


def idle_check():
    """Stop the model servers after IDLE_S with no model call and nothing to do."""
    with lock:
        t = state["warm_thread"]
        busy = state["running"] or tour["running"] or (t and t.is_alive()) \
            or any(j["status"] == "waiting" for j in jobs.values())
        up = any(s["child"] is not None for s in servers.values())
    if up and not busy and time.time() - state["last_call"] > IDLE_S:
        stop_models()


def keeper():
    while True:
        time.sleep(30)
        try:
            idle_check()
        except Exception as e:
            error("keeper: %r" % (e,))


class Counted:
    """Passes each call to the real model and notes the time, for the idle check."""
    def __init__(self, inner):
        self.inner = inner

    def chat(self, model, messages, max_tokens=256, seed=0, temperature=0.0):
        state["last_call"] = time.time()
        try:
            return self.inner.chat(model, messages, max_tokens=max_tokens, seed=seed,
                                   temperature=temperature)
        finally:
            state["last_call"] = time.time()

    def __getattr__(self, name):
        return getattr(self.inner, name)


def make_model(cached=False):
    m = core("model")
    if m is None:
        raise RuntimeError("the swarm's core is not installed yet (nahil/model.py)")
    if FAKE:
        inner = m.FakeModel()
    else:
        inner = Counted(m.HttpModel({mid: "http://127.0.0.1:%d" % s["port"]
                                     for mid, s in servers.items()}))
    return m.CachedModel(inner, CACHE_PATH) if cached else inner


# ---------------------------------------------------------------- raw model calls (agents)
chat_state = {"model": None}


def chat_calls(calls):
    """Run the calls at once (the model servers have several slots) and keep their order.
    Replies are cached like the tournament's. A failed call yields {"error": ...}."""
    with lock:
        if chat_state["model"] is None:
            chat_state["model"] = make_model(cached=True)
        model = chat_state["model"]
    out = [None] * len(calls)

    def one(i, c):
        try:
            if not isinstance(c, dict) or c.get("model") not in servers:
                raise ValueError("unknown model")
            msgs = c.get("messages")
            if not isinstance(msgs, list) or not msgs or len(json.dumps(msgs)) > 60000:
                raise ValueError("messages missing or too long")
            r = model.chat(c["model"], msgs, max_tokens=max(1, min(int(c.get("max_tokens", 256)), 1024)),
                           seed=int(c.get("seed", 0)), temperature=float(c.get("temperature", 0.0)))
            out[i] = {"text": r.text, "prompt_tokens": r.prompt_tokens,
                      "completion_tokens": r.completion_tokens}
        except Exception as e:
            out[i] = {"error": str(e)[:300]}

    threads = [threading.Thread(target=one, args=(i, c), daemon=True) for i, c in enumerate(calls)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return out


# ---------------------------------------------------------------- members
def load_agents():
    """Agent keys: agents.json lists, per agent, a name, the SHA-256 of its key, and whether
    it may start and stop tournaments. The keys themselves are never in the repo. An agent key
    works only in this app. To revoke one, delete its entry."""
    out = {}
    try:
        with open(os.path.join(HERE, "agents.json"), encoding="utf-8") as f:
            for a in json.load(f).get("agents", []):
                if a.get("name") and re.match(r"^[0-9a-f]{64}$", str(a.get("sha256", ""))):
                    out[a["sha256"]] = {"name": str(a["name"])[:40], "tournament": bool(a.get("tournament"))}
    except (OSError, ValueError):
        pass
    return out


AGENTS = load_agents()


def agent_of(key):
    """The agent record behind a key, or None."""
    key = (key or "").strip()
    if not key:
        return None
    return AGENTS.get(hashlib.sha256(key.encode("utf-8")).hexdigest())


def member_of(key):
    """The account name behind a key, or None. Asks the llm app; remembers for 5 minutes."""
    key = (key or "").strip()
    if not key:
        return None
    agent = agent_of(key)
    if agent:
        return agent["name"]
    if FAKE:
        return key[:40]
    with lock:
        hit = auth.get(key)
    if hit and time.time() - hit[1] < AUTH_CACHE_S:
        return hit[0]
    try:
        name = get_json(LLM_APP + "/api/me", headers={"X-Key": key}, timeout=10, local=True).get("name")
    except urllib.error.HTTPError as e:
        if e.code not in (401, 403):
            raise Refuse(503, "the accounts service does not answer; try again soon")
        name = None
    except Exception:
        raise Refuse(503, "the accounts service does not answer; try again soon")
    with lock:
        if len(auth) > 2000:
            auth.clear()
        auth[key] = (name if isinstance(name, str) and name else None, time.time())
        return auth[key][0]


def sim_of(name):
    """The simulated phone of a member: the six phones in rotation, by first appearance."""
    pop = population()
    with lock:
        names = read_json(MEMBERS_PATH, {}).get("names", [])
        if name not in names:
            names.append(name)
            write_json(MEMBERS_PATH, {"names": names})
    return pop[names.index(name) % len(pop)]


# ---------------------------------------------------------------- jobs
def new_job(member, kind, question, docs, constitution):
    phone = sim_of(member)
    with lock:
        state["seq"] += 1
        job = {"id": secrets.token_hex(6), "seq": state["seq"], "created": time.time(),
               "member": member, "sim": phone.owner, "phone": phone.id, "kind": kind,
               "question": question, "docs": docs, "constitution": constitution,
               "status": "waiting", "entries": [], "outcome": None, "error": None,
               "stop": False, "run_no": None}
        jobs[job["id"]] = job
    wake.set()
    return job


def queue_order():
    """The waiting jobs, the next to run first: the member with the least work so far,
    then arrival. Call with the lock held."""
    waiting = [j for j in jobs.values() if j["status"] == "waiting" and not j.get("live")]
    return sorted(waiting, key=lambda j: (work.get(j["member"], 0.0), j["seq"]))


def finish(job, status, outcome=None, err=None):
    """Close a job: keep its outcome, add its work to its member's count, save it."""
    out = {"answer": None, "full_answer": "", "wait_s": 0.0, "work_s": 0.0, "wasted_s": 0.0,
           "human_questions": 0, "calls": 0}
    out.update(outcome or {})
    with lock:
        job["status"], job["outcome"], job["error"] = status, out, err
        job["ended"] = time.time()
        work[job["member"]] = work.get(job["member"], 0.0) + float(out["work_s"] or 0)
        saved = {k: v for k, v in job.items() if k != "stop"}
        done = [j for j in jobs.values() if j["status"] in FINAL]
        for old in done[:max(0, len(done) - KEEP_JOBS)]:
            del jobs[old["id"]]
    try:
        write_json(os.path.join(JOBS_DIR, job["id"] + ".json"), saved)
    except Exception as e:
        error("saving job %s: %r" % (job["id"], e))


def run(job):
    """Run one job with the engine, keeping its board as it grows."""
    try:
        eng, types = core("engine"), core("types")
        cons = presets().get(job["constitution"])
        if eng is None or cons is None:
            raise RuntimeError("the swarm's core is not installed yet (nahil/engine.py)")
        j = types.Job(id=job["id"], owner=job["sim"], kind=job["kind"], question=job["question"],
                      docs=[types.Doc(id="d%d" % (i + 1), title=d["title"], text=d["text"])
                            for i, d in enumerate(job["docs"])])

        def on_entry(e):
            with lock:
                job["entries"].append(plain(e))
        phones = population()
        if cons.name == "alone":
            # "alone" means the asker's own phone and no other, as in the tournament's baseline.
            # (Until 28 December the page ran it with all six phones, which was "fast".)
            phones = [ph for ph in phones if ph.owner == job["sim"]] or phones
        out = eng.run_job(j, cons, phones, make_model(), seed=0, on_entry=on_entry,
                          should_stop=lambda: job["stop"], ask_owner=None)
        d = plain(out)
        with lock:  # the outcome's board is the full one; ours may lack a tail
            full = [plain(e) for e in d.pop("entries", None) or []]
            job["entries"].extend(full[len(job["entries"]):])
        status = d.pop("status", "done")
        d.pop("job_id", None)
        err = None
        if status == "failed" and job["entries"]:  # the engine says why on the last line
            err = str((job["entries"][-1].get("body") or {}).get("error") or "")[:300] or None
        finish(job, status if status in FINAL else "failed", d, err)
    except Exception as e:
        error("job %s: %r" % (job["id"], e))
        finish(job, "failed", None, str(e)[:300] or repr(e))


def runner():
    """Forever: when the models are up, run the next waiting job."""
    while True:
        wake.wait(1)
        wake.clear()
        try:
            with lock:
                waiting = queue_order()
            if not waiting or state["hold"]:
                continue
            if not models_ready():
                warm()
                continue
            with gate:  # tell the tournament to wait, then wait for its running jobs
                gate_state["member"] = True
                while gate_state["tour"] > 0:
                    gate.wait(1)
            try:
                with lock:
                    waiting = queue_order()
                    job = waiting[0] if waiting else None
                    if job:
                        state["run_no"] += 1
                        job["status"], job["run_no"] = "running", state["run_no"]
                        job["started"] = time.time()
                        state["running"] = job["id"]
                if job:
                    run(job)
            finally:
                with lock:
                    state["running"] = None
                    more = bool(queue_order())
                with gate:
                    gate_state["member"] = False
                    gate.notify_all()
                if more:
                    wake.set()
        except Exception as e:
            error("runner: %r" % (e,))


def load_jobs():
    """At start: every member's work so far, and the newest saved jobs for the page."""
    old = []
    for fn in os.listdir(JOBS_DIR):
        j = read_json(os.path.join(JOBS_DIR, fn), None) if fn.endswith(".json") else None
        if isinstance(j, dict) and JOB_ID.match(str(j.get("id", ""))) and j.get("member"):
            work[j["member"]] = work.get(j["member"], 0.0) + float((j.get("outcome") or {}).get("work_s") or 0)
            old.append(j)
    old.sort(key=lambda j: j.get("created", 0))
    for j in old[-30:]:
        j["stop"] = False
        j["seq"] = 0
        jobs[j["id"]] = j


def find_job(jid):
    """A job from memory or from its saved file, or None."""
    if not JOB_ID.match(jid):
        return None
    with lock:
        j = jobs.get(jid)
    return j or read_json(os.path.join(JOBS_DIR, jid + ".json"), None)


def may_stop(name, job):
    if name == OWNER or name == job["member"]:
        return True
    c = presets().get(job["constitution"])
    return bool(c) and c.stop == "any_member" and not job.get("live")


def job_view(job, since, name):
    with lock:
        pos = None
        if job["status"] == "running":
            pos = 0
        elif job["status"] == "waiting":
            ahead = queue_order()
            busy = any(j["status"] == "running" for j in jobs.values())
            pos = ahead.index(job) + 1 + (1 if busy else 0) if job in ahead else None
        entries = job["entries"][since:]
        return {"id": job["id"], "member": job["member"], "sim": job["sim"], "phone": job["phone"],
                "kind": job["kind"], "question": job["question"], "constitution": job["constitution"],
                "status": job["status"], "position": pos, "entries": entries,
                "next": since + len(entries), "outcome": job["outcome"], "error": job["error"],
                "run_no": job.get("run_no"), "may_stop": job["status"] not in FINAL and may_stop(name, job),
                "live": bool(job.get("live")), "real_s": job.get("real_s"),
                "note": job.get("note"),
                # replies that the phones have given in this job so far: the board shows a
                # reading only when all of them are in, and a slow phone should not look stuck
                "got": (max(0, room().answered - job["got0"])
                        if job.get("live") and job["status"] == "running" and job.get("got0") is not None else None),
                "phones": job.get("phones"),
                # what the asker said about the answer (true, false, or None: nothing yet);
                # other members are not told
                "feedback": feedback.get(job["id"]) if name == job["member"] else None,
                "models_ready": models_ready()}


def recent_jobs():
    with lock:
        last = sorted(jobs.values(), key=lambda j: j.get("created", 0), reverse=True)[:30]
        return [{"id": j["id"], "member": j["member"], "kind": j["kind"],
                 "question": j["question"][:300], "constitution": j["constitution"],
                 "status": j["status"], "answer": (j["outcome"] or {}).get("answer")} for j in last]


def check_ask(req):
    """The cleaned fields of an api/ask request, or Refuse."""
    kind = req.get("kind")
    if kind not in ("read", "opinion"):
        raise Refuse(400, 'kind must be "read" or "opinion"')
    q = req.get("question")
    if not isinstance(q, str) or not q.strip():
        raise Refuse(400, "write a question")
    q = q.strip()
    if len(q) > MAX_QUESTION:
        raise Refuse(400, "the question is too long: %d characters, up to %d" % (len(q), MAX_QUESTION))
    docs = []
    if kind == "read":
        raw = req.get("docs")
        if not isinstance(raw, list) or not raw:
            raise Refuse(400, "a reading job needs at least one document")
        if len(raw) > MAX_DOCS:
            raise Refuse(400, "too many documents: %d, up to %d" % (len(raw), MAX_DOCS))
        for i, d in enumerate(raw):
            if not isinstance(d, dict) or not isinstance(d.get("text"), str) or not d["text"].strip():
                raise Refuse(400, "document %d has no text" % (i + 1))
            title = d.get("title") if isinstance(d.get("title"), str) else ""
            docs.append({"title": title.strip()[:200] or "document %d" % (i + 1), "text": d["text"]})
        total = sum(len(d["title"]) + len(d["text"]) for d in docs)
        if total > MAX_DOC_CHARS:
            raise Refuse(400, "the documents are too long: %d characters in total, up to %d"
                         % (total, MAX_DOC_CHARS))
    known = presets()
    if not known:
        raise Refuse(503, "the swarm's core is not installed yet")
    cons = req.get("constitution") or next(iter(known))
    if cons not in known:
        raise Refuse(400, "unknown constitution; one of: %s" % ", ".join(known))
    return kind, q, docs, cons


# ---------------------------------------------------------------- real phones (the live room)
# A member's phone opens phone.html, runs a small model inside its browser, and joins the room.
# A live job runs with the engine over the phones that are in the room, under the rules that the
# experiments recommend (RESULTS.md, "What a community should adopt"): the strongest phone writes
# the final answer, the weakest do not read while stronger ones are here, every passage has two
# readers, and the reading is dealt by lot.
LIVE_RULES = {"name": "live", "assign": "lot", "copies": 2, "check": "none", "lead": "strongest",
              "readers": 2, "readers_max": 2}
# The lab's own machine may take part as one more member, with the strong model. A phone's
# browser holds only the small model, and the experiments say that the gain in accuracy comes
# from a strong phone writing the final answer; in a room of phones the lab's machine is that.
HOUSE = {"id": "lab", "owner": "lab", "model": "qwen3.5-4b"}
HOUSE_WAIT_S = 300                  # how long a live job waits for the lab's model to wake


def live_rules(phones):
    """The room's rules for these phones: mid phones read when there are any, and otherwise
    the weak ones do; strong ones only write the final answer when anybody else can read."""
    rules = dict(LIVE_RULES)
    least = min(p.strength for p in phones)
    rules["readers"] = 2 if any(p.strength == 2 for p in phones) else 1
    if least >= 3:
        rules["readers_max"] = 0
    return rules


def house_phone():
    types = core("types")
    spec = model_table().get(HOUSE["model"]) or LOCAL_MODELS[HOUSE["model"]]
    return types.Phone(id=HOUSE["id"], owner=HOUSE["owner"], model=HOUSE["model"],
                       decode_tps=spec["decode_tps"], prefill_tps=spec["prefill_tps"], strength=3)
# What a phone's page offers. Files and sizes as listed on Hugging Face on 31 December 2026.
PHONE_MODELS = [
    {"id": "qwen3.5-0.8b", "class": "weak", "repo": "ggml-org/Qwen3.5-0.8B-GGUF",
     "file": "Qwen3.5-0.8B-Q4_0.gguf", "mb": 563},
    {"id": "gemma-4-e2b", "class": "mid", "repo": "ggml-org/gemma-4-E2B-it-GGUF",
     "file": "gemma-4-E2B-it-Q4_0.gguf", "mb": 2841},
    {"id": "qwen3.5-4b", "class": "strong", "repo": "ggml-org/Qwen3.5-4B-GGUF",
     "file": "Qwen3.5-4B-Q4_K_M.gguf", "mb": 3032},
]
MAX_ROOM = 60                       # phones in the room
LIVE_RETRIES = 2                    # a job starts again when a phone leaves in the middle
live = {"room": None}
live_wake = threading.Event()


def room():
    with lock:
        if live["room"] is None:
            m = core("live")
            if m is None:
                raise Refuse(503, "the swarm's core is not installed yet (nahil/live.py)")
            live["room"] = m.Room()
        return live["room"]


def room_view():
    try:
        phones = room().view()
    except Refuse:
        phones = []
    with lock:
        waiting = sum(1 for j in jobs.values() if j.get("live") and j["status"] == "waiting")
        running = [j["id"] for j in jobs.values() if j.get("live") and j["status"] == "running"]
    with lock:
        house = (servers.get(HOUSE["model"]) or {}).get("phase", "asleep")
    return {"phones": phones, "models": phone_models(), "waiting": waiting, "running": running,
            "rules": LIVE_RULES, "house": {"model": HOUSE["model"], "ready": FAKE or house == "ready"}}


def phone_join(name, req):
    spec = next((m for m in PHONE_MODELS if m["id"] == req.get("model")), None)
    if spec is None:
        raise Refuse(400, "unknown model; one of: %s" % ", ".join(m["id"] for m in PHONE_MODELS))
    r = room()
    if len(r.view()) >= MAX_ROOM:
        raise Refuse(429, "the room is full")
    try:
        pid, token = r.join(name, spec["id"], spec["class"], float(req.get("decode_tps") or 0),
                            float(req.get("prefill_tps") or 0), device=str(req.get("device") or "")[:60])
    except (TypeError, ValueError) as e:
        raise Refuse(400, str(e) or "bad request")
    note("phone %s of %s joined the room (%s)" % (pid, name, spec["id"]))
    return {"phone": pid, "token": token, "class": spec["class"]}


def phone_call(req, what):
    """next | done | beat | leave, from a phone that is in the room."""
    r = room()
    pid, token = str(req.get("phone") or ""), str(req.get("token") or "")
    try:
        if what == "next":
            return {"call": r.next(pid, token, wait_s=20.0)}
        if what == "leave":
            r.leave(pid, token)
            return {"ok": True}
        if what == "beat":
            r.beat(pid, token)
            return {"ok": True}
        ok = r.done(pid, token, str(req.get("id") or ""), text=req.get("text"),
                    prompt_tokens=int(req.get("prompt_tokens") or 0),
                    completion_tokens=int(req.get("completion_tokens") or 0),
                    secs=float(req.get("secs") or 0), error=req.get("error"),
                    read_tps=float(req.get("read_tps") or 0), write_tps=float(req.get("write_tps") or 0))
        return {"ok": ok}
    except KeyError:
        raise Refuse(410, "this phone is no longer in the room; join again")
    except (TypeError, ValueError):
        raise Refuse(400, "bad request")


def new_live_job(member, kind, question, docs, house=True):
    with lock:
        state["seq"] += 1
        job = {"id": secrets.token_hex(6), "seq": state["seq"], "created": time.time(),
               "member": member, "sim": member, "phone": "", "kind": kind,
               "question": question, "docs": docs, "constitution": "live", "live": True,
               "status": "waiting", "entries": [], "outcome": None, "error": None,
               "stop": False, "run_no": None, "real_s": None, "phones": None,
               "house": bool(house), "note": None}
        jobs[job["id"]] = job
    live_wake.set()
    return job


def run_live(job):
    """Run one job over the phones in the room. When a phone leaves in the middle, the job
    starts again with the phones that are left."""
    began = time.time()
    try:
        eng, types, lv, cm = core("engine"), core("types"), core("live"), core("constitution")
        if None in (eng, types, lv, cm):
            raise RuntimeError("the swarm's core is not installed yet")
        house = None
        if job.get("house"):
            # The lab's machine sleeps when nobody uses it: wake it, and wait for it a while.
            end = time.time() + HOUSE_WAIT_S
            while not models_ready() and time.time() < end and not job["stop"]:
                with lock:
                    job["note"] = "waking"
                warm()
                time.sleep(2)
            with lock:
                job["note"] = None if models_ready() else "no-house"
            if models_ready():
                house = house_phone()
            began = time.time()
        j = types.Job(id=job["id"], owner=job["member"], kind=job["kind"], question=job["question"],
                      docs=[types.Doc(id="d%d" % (i + 1), title=d["title"], text=d["text"])
                            for i, d in enumerate(job["docs"])])
        out = None
        for attempt in range(LIVE_RETRIES + 1):
            phones = room().population()
            if not phones:
                raise RuntimeError("there is no phone in the room")
            if house is not None:
                phones = phones + [house]
            cons = cm.from_dict(live_rules(phones))
            with lock:
                job["entries"] = []
                job["phones"] = [{"id": p.id, "member": p.owner, "strength": p.strength} for p in phones]
                job["got0"] = room().answered

            def on_entry(e):
                with lock:
                    job["entries"].append(plain(e))
            out = eng.run_job(j, cons, phones, lv.LiveModel(room(), make_model() if house else None),
                              seed=job["seq"] * 31 + attempt,
                              on_entry=on_entry, should_stop=lambda: job["stop"], ask_owner=None)
            if out.status != "failed" or job["stop"]:
                break
            note("live job %s: attempt %d failed, %d phones were in the room" % (job["id"], attempt + 1, len(phones)))
        d = plain(out)
        with lock:
            full = [plain(e) for e in d.pop("entries", None) or []]
            job["entries"].extend(full[len(job["entries"]):])
            job["real_s"] = round(time.time() - began, 1)
        status = d.pop("status", "done")
        d.pop("job_id", None)
        err = None
        if status == "failed" and job["entries"]:
            err = str((job["entries"][-1].get("body") or {}).get("error") or "")[:300] or None
        finish(job, status if status in FINAL else "failed", d, err)
    except Exception as e:
        error("live job %s: %r" % (job["id"], e))
        with lock:
            job["real_s"] = round(time.time() - began, 1)
        finish(job, "failed", None, str(e)[:300] or repr(e))


def live_runner():
    """Forever: run the next waiting live job, one at a time, in the order they were asked."""
    while True:
        live_wake.wait(1)
        live_wake.clear()
        try:
            with lock:
                waiting = sorted((j for j in jobs.values() if j.get("live") and j["status"] == "waiting"),
                                 key=lambda j: j["seq"])
                job = waiting[0] if waiting else None
                if job:
                    job["status"], job["started"] = "running", time.time()
            if job:
                run_live(job)
                live_wake.set()
        except Exception as e:
            error("live runner: %r" % (e,))


def live_sample():
    """A generated reading task to try the room with: a pile of documents and a question."""
    ev = core("evalset")
    if ev is None:
        raise Refuse(503, "the swarm's core is not installed yet")
    t = ev.generate_read(1, secrets.randbelow(10**6) + 1000, docs_per_pile=8)[0]
    return {"question": t.job.question, "answer": t.gold,
            "docs": [{"title": d.title, "text": d.text} for d in t.job.docs]}


def static_file(name):
    """A file of the phone page's library, or None. Only the names we ship."""
    if name not in STATIC:
        return None
    path = os.path.join(HERE, "lib", *name.split("/"))
    try:
        with open(path, "rb") as f:
            return f.read(), STATIC[name]
    except OSError:
        return None


# For tests and for a room with no way out to Hugging Face: with NAHIL_MODEL_DIR set, the phone
# page takes the model files from this server (the folder holds the GGUF files by their names).
MODEL_DIR = os.environ.get("NAHIL_MODEL_DIR") or ""


def phone_models():
    out = []
    for m in PHONE_MODELS:
        m = dict(m)
        if MODEL_DIR and os.path.isfile(os.path.join(MODEL_DIR, m["file"])):
            m["url"] = "models/" + m["file"]
        out.append(m)
    return out


STATIC = {"wllama/index.js": "text/javascript; charset=utf-8",
          "wllama/wllama.wasm": "application/wasm",
          "wllama/compat/wllama.wasm": "application/wasm"}


# ---------------------------------------------------------------- feedback
def read_feedback():
    """The lines of feedback.jsonl, oldest first. A broken line is skipped."""
    out = []
    try:
        with open(FEEDBACK_PATH, encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict) and isinstance(d.get("job"), str):
                    out.append(d)
    except OSError:
        pass
    return out


def load_feedback():
    """At start: which jobs already have feedback."""
    for d in read_feedback():
        feedback.setdefault(d["job"], d.get("right"))


def add_feedback(name, req):
    """One tap under an answer: the member who asked the job says whether it is right.
    Once per job: a second send changes nothing and is refused."""
    jid, right = req.get("job"), req.get("right")
    if not isinstance(right, bool):
        raise Refuse(400, '"right" must be true or false')
    job = find_job(jid) if isinstance(jid, str) else None
    if not job:
        raise Refuse(404, "no such job")
    if job["member"] != name:
        raise Refuse(403, "only %s may say whether this answer is right" % job["member"])
    if job["status"] not in ("done", "deadline"):
        raise Refuse(400, "this job has no answer")
    with lock:
        if jid in feedback:
            raise Refuse(409, "feedback on this job was already sent")
        line = {"time": now(), "member": name, "job": jid, "kind": job["kind"],
                "constitution": job["constitution"], "right": right}
        with open(FEEDBACK_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
        feedback[jid] = right
    return {"ok": True}


# ---------------------------------------------------------------- tournament
def gated_run_job(*args, **kw):
    """engine.run_job for the tournament: it waits while a member's job waits or runs."""
    eng = core("engine")
    with gate:
        while not tour["stop"]:
            with lock:
                waiting = any(j["status"] == "waiting" for j in jobs.values()) and not state["hold"]
            if not (gate_state["member"] or waiting):
                break
            gate.wait(0.5)
        gate_state["tour"] += 1
    try:
        return eng.run_job(*args, **kw)
    finally:
        with gate:
            gate_state["tour"] -= 1
            gate.notify_all()


def tour_progress(*args, **kw):
    """Keep what the tournament tells us: done, total and the current row, in any form."""
    d = dict(kw)
    if len(args) == 1 and isinstance(args[0], dict):
        d.update(args[0])
    else:
        d.update(zip(("done", "total", "row"), args))
    with lock:
        for k in ("done", "total"):
            if isinstance(d.get(k), (int, float)):
                tour[k] = int(d[k])
        row = d.get("row", d.get("current"))
        if row is not None:
            tour["row"] = plain(row)


def tour_run(n_read, n_opinion, seed, names, classes=None, search=None, communities=None,
             custom=None, seeds=None):
    """classes: None for the six phones of stage 0, or a list of class names, one per phone.
    search: None for a tournament, or {"start", "rounds", "wait_weight"} for an amendment search.
    communities: None for the plain reading tasks, or how many communities share each pile.
    custom: constitutions written out in the request, by name. seeds: None, or several sets
    of tasks (n_read and n_opinion of each) in one run."""
    model = None
    try:
        t, ev = core("tournament"), core("evalset")
        tasks = []
        for sd in (seeds or [seed]):
            if communities:
                tasks += list(ev.generate_read_archive(n_read, sd, communities=communities))
            else:
                tasks += list(ev.generate_read(n_read, sd))
        for sd in (seeds or [seed]):
            tasks += list(ev.generate_opinion(n_opinion, sd))
        known = dict(presets())
        known.update(custom or {})
        cons = [known[n] for n in names]
        phones = core("phones").population(classes) if classes else population()
        while not models_ready():
            if tour["stop"]:
                return
            warm()
            time.sleep(1)
        model = make_model(cached=True)
        if search:
            res = t.evolve(known[search["start"]], tasks, phones, model, gated_run_job,
                           core("constitution").neighbours, rounds=search["rounds"],
                           wait_weight=search["wait_weight"], seed=seed, out_path=TOUR_PATH,
                           progress=tour_progress, should_stop=lambda: tour["stop"],
                           alone=known.get("alone"), workers=TOUR_WORKERS)
        else:
            res = t.run(cons, tasks, phones, model, gated_run_job, seed=seed,
                        out_path=TOUR_PATH, progress=tour_progress, should_stop=lambda: tour["stop"],
                        alone=known.get("alone"), workers=TOUR_WORKERS,
                        extra={"setup": {"communities": communities or 0,
                                         "phone_classes": classes or "default",
                                         "seeds": seeds or [seed]}})
        try:
            fresh = os.path.getmtime(TOUR_PATH) >= tour["started"] - 1
        except OSError:
            fresh = False
        if isinstance(res, dict) and not fresh:  # the tournament did not save it itself
            write_json(TOUR_PATH, res)
    except Exception as e:
        with lock:
            tour["error"] = str(e)[:300] or repr(e)
        error("tournament: %r" % (e,))
    finally:
        if hasattr(model, "close"):
            model.close()  # the cache's file
        saved = tour_keep()
        with lock:
            tour["running"], tour["ended"] = False, time.time()
            if tour["stop"]:
                del tour_queue[:]           # a stop also drops the runs still waiting
            nxt = tour_queue.pop(0) if tour_queue else None
        note("tournament ended%s" % (", kept as %s" % saved if saved else ""))
        while nxt is not None:              # the next run of the queue, if any
            try:
                tour_start(nxt)
                nxt = None
            except Exception as e:
                error("queued run not started: %r" % (e,))
                with lock:
                    nxt = tour_queue.pop(0) if tour_queue else None


def tour_keep():
    """Copy the finished run's results to the folder of kept runs; return the copy's name."""
    try:
        res = read_json(TOUR_PATH, None)
        if not isinstance(res, dict) or os.path.getmtime(TOUR_PATH) < (tour["started"] or 0) - 1:
            return None
        os.makedirs(TOUR_SAVED, exist_ok=True)
        name = "%s-%s.json" % (time.strftime("%Y%m%d-%H%M%S"), tour.get("label") or "run")
        write_json(os.path.join(TOUR_SAVED, name), res)
        return name
    except Exception as e:
        error("keeping the run's results: %r" % (e,))
        return None


def tour_saved(name=None):
    """The kept runs: their names, or one of them."""
    try:
        names = sorted(f for f in os.listdir(TOUR_SAVED) if re.match(r"^[0-9]{8}-[0-9]{6}-[a-z0-9-]{1,40}\.json$", f))
    except OSError:
        names = []
    if name is None:
        return {"saved": names}
    if name not in names:
        raise Refuse(404, "no such kept run")
    return {"name": name, "results": read_json(os.path.join(TOUR_SAVED, name), None)}


def tour_enqueue(req):
    """Several runs, one after another. Every request is checked first; nothing starts if one is bad."""
    runs = req.get("runs")
    if not isinstance(runs, list) or not 1 <= len(runs) <= MAX_TOUR_QUEUE:
        raise Refuse(400, "runs must be a list of 1 to %d requests" % MAX_TOUR_QUEUE)
    for i, r in enumerate(runs):
        try:
            tour_start(json.loads(json.dumps(r)), dry=True)   # checked on a copy: the check edits it
        except Refuse as e:
            raise Refuse(e.code, "run %d: %s" % (i + 1, e.msg))
    with lock:
        if tour["running"] or tour_queue:
            raise Refuse(409, "a tournament is already running")
        tour_queue.extend(runs[1:])
    try:
        tour_start(runs[0])
    except Exception:
        with lock:
            del tour_queue[:]
        raise


def tour_start(req, dry=False):
    """Check a request for a run and start it. dry: only check it (for the queue)."""
    if not isinstance(req, dict):
        raise Refuse(400, "a run is a JSON object")
    if core("tournament") is None or core("evalset") is None or core("engine") is None:
        raise Refuse(503, "the tournament is not installed yet (nahil/tournament.py)")
    label = req.get("label") or "run"
    if not isinstance(label, str) or not re.match(r"^[a-z0-9-]{1,40}$", label):
        raise Refuse(400, "label: 1 to 40 small letters, digits or dashes")
    try:
        n_read, n_op = int(req.get("read") or 0), int(req.get("opinion") or 0)
        seed = int(req.get("seed") or 0)
    except (TypeError, ValueError):
        raise Refuse(400, "read, opinion and seed must be whole numbers")
    if not (0 <= n_read <= MAX_READ and 0 <= n_op <= MAX_OPINION) or n_read + n_op == 0:
        raise Refuse(400, "up to %d reading tasks and %d opinion tasks, and at least one task"
                     % (MAX_READ, MAX_OPINION))
    known = presets()
    names = req.get("constitutions")
    if names is None:
        names = list(known)
    if not isinstance(names, list) or not names:
        raise Refuse(400, "constitutions must be null or a list")
    # An entry is the name of a known constitution, or a constitution written out in full
    # (a JSON object with a name of its own), so a variant can be tested without adding it
    # to the list the members see.
    custom = {}
    for i, n in enumerate(names):
        if isinstance(n, dict):
            try:
                c = core("constitution").from_dict(n)
            except (ValueError, TypeError) as e:
                raise Refuse(400, "constitution %d: %s" % (i + 1, e))
            if c.name in known or c.name in custom or c.name.startswith("alone"):
                raise Refuse(400, "constitution %d: the name %r is taken" % (i + 1, c.name))
            cm = core("constitution")
            if c.copies > getattr(cm, "MAX_COPIES", 4) or c.readers > getattr(cm, "MAX_READERS", 3):
                raise Refuse(400, "constitution %d: too many copies or too high a reading level" % (i + 1))
            custom[c.name] = c
            names[i] = c.name
        elif n not in known:
            raise Refuse(400, "constitutions: names from %s, or JSON objects" % ", ".join(known))
    # The tournament keeps the name "alone" for its own baselines (one phone alone).
    names = [n for n in names if n != "alone" and not n.startswith("alone@")]
    if not names:
        raise Refuse(400, '"alone" is always run as the baseline; name another constitution too')
    # Optional: several sets of tasks in one run ("seeds"), each of the sizes given.
    seeds = req.get("seeds")
    if seeds is not None:
        if (not isinstance(seeds, list) or not 1 <= len(seeds) <= MAX_TOUR_SEEDS
                or any(not isinstance(x, int) or isinstance(x, bool) for x in seeds)
                or len(set(seeds)) != len(seeds)):
            raise Refuse(400, "seeds must be a list of 1 to %d different whole numbers" % MAX_TOUR_SEEDS)
        seed = seeds[0]
    # Optional: other phones than the six of stage 0, one class name for each phone.
    classes = req.get("phones")
    if classes is not None:
        ph = core("phones")
        if (ph is None or not isinstance(classes, list) or not 1 <= len(classes) <= MAX_TOUR_PHONES
                or any(c not in ph.CLASSES for c in classes)):
            raise Refuse(400, "phones must be a list of 1 to %d class names: weak, mid or strong"
                         % MAX_TOUR_PHONES)
    # Optional: reading piles shared by several communities (a larger archive).
    communities = req.get("communities")
    if communities is not None:
        top = getattr(core("evalset"), "MAX_COMMUNITIES", 0)
        if not isinstance(communities, int) or isinstance(communities, bool) or not 1 <= communities <= top:
            raise Refuse(400, "communities must be a whole number from 1 to %d" % top)
    # Optional: an amendment search from one constitution instead of a tournament.
    search = None
    if req.get("evolve") is not None:
        if core("constitution") is None or req["evolve"] not in known or req["evolve"] == "alone":
            raise Refuse(400, "evolve must name a constitution other than alone")
        try:
            rounds, weight = int(req.get("rounds") or 2), float(req.get("wait_weight") or 0.0)
        except (TypeError, ValueError):
            raise Refuse(400, "rounds must be a whole number and wait_weight a number")
        if not (1 <= rounds <= 4 and 0.0 <= weight <= 1.0):
            raise Refuse(400, "rounds from 1 to 4, wait_weight from 0 to 1")
        search = {"start": req["evolve"], "rounds": rounds, "wait_weight": weight}
    if dry:
        return
    with lock:
        if tour["running"]:
            raise Refuse(409, "a tournament is already running")
        tour.update({"running": True, "stop": False, "done": 0, "total": 0, "row": None,
                     "error": None, "started": time.time(), "ended": None, "label": label})
    note("%s started: %d reading, %d opinion, seed %d%s%s"
         % ("amendment search" if search else "tournament", n_read, n_op, seed,
            (", %d phones" % len(classes) if classes else "")
            + (", %d communities a pile" % communities if communities else ""),
            ", from %s" % search["start"] if search else ""))
    threading.Thread(target=tour_run, args=(n_read, n_op, seed, names, classes, search, communities,
                                            custom, seeds), daemon=True).start()


tour_file = {"stamp": None, "short": None}  # the saved results without the long lists


def tour_view(full=False):
    """The tournament's progress and its saved results. The file also lists every single
    job; the page does not need that, so it is left out unless full is asked for."""
    with lock:
        out = {k: tour[k] for k in ("running", "done", "total", "row", "error", "started", "ended", "label")}
        out["queued"] = len(tour_queue)
    out["available"] = core("tournament") is not None
    if full:
        out["results"] = read_json(TOUR_PATH, None)
        return out
    try:
        st = os.stat(TOUR_PATH)
        stamp = (st.st_mtime, st.st_size)
    except OSError:
        stamp = None
    with lock:
        if stamp != tour_file["stamp"]:
            res = read_json(TOUR_PATH, None) if stamp else None
            if isinstance(res, dict):
                res = {k: v for k, v in res.items() if k != "tasks"}
                if isinstance(res.get("meta"), dict):
                    res["meta"] = {k: v for k, v in res["meta"].items() if k != "task_ids"}
            tour_file.update(stamp=stamp, short=res)
        out["results"] = tour_file["short"]
    return out


# ---------------------------------------------------------------- state and status
def state_view():
    table = model_table()
    with lock:
        models = [{"id": mid, "repo": s["repo"], "quant": s["quant"], "class": s["class"],
                   "phase": s["phase"]} for mid, s in servers.items()]
        queue = sum(1 for j in jobs.values() if j["status"] == "waiting")
        out = {"models": models, "queue": queue,
               "busy": any(j["status"] == "running" for j in jobs.values()),
               "tournament": {"running": tour["running"]}, "fake": FAKE,
               "limits": {"question": MAX_QUESTION, "docs": MAX_DOCS, "doc_chars": MAX_DOC_CHARS,
                          "read": MAX_READ, "opinion": MAX_OPINION}}
    out["phones"] = [phone_view(p, table) for p in population()]
    out["presets"] = preset_views()
    return out


def status_text():
    with lock:
        lines = ["nahil on 127.0.0.1:%d  (%s)%s" % (state["port"], now(), "  FAKE models" if FAKE else ""),
                 "data: " + DATA, ""]
        for mid, s in servers.items():
            lines.append("%-16s port %d  %s" % (mid, s["port"], s["phase"]))
        lines += ["", "queue: %d waiting, %s" % (
            sum(1 for j in jobs.values() if j["status"] == "waiting"),
            "one running" if state["running"] else "none running"),
            "tournament: %s, %d of %d%s" % ("running" if tour["running"] else "not running",
                                            tour["done"], tour["total"],
                                            " (%s; %d more queued)" % (tour.get("label"), len(tour_queue))
                                            if tour["running"] or tour_queue else ""),
            "work so far: %.0f phone-seconds for %d members" % (sum(work.values()), len(work)),
            "last error: %s" % (state["last_error"] or "none"), "", "== notes"] + state["notes"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- http
class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype, isolate=False, keep=False):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=86400" if keep else "no-store")
        if isolate:
            # The phone page runs a model on several threads, which a browser allows only to
            # a page that is isolated from other sites.
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(body)

    def send_model(self, name):
        """A model file from NAHIL_MODEL_DIR, whole or the range asked for."""
        if not MODEL_DIR or name not in [m["file"] for m in PHONE_MODELS]:
            return self.send(404, "not found\n", "text/plain; charset=utf-8")
        path = os.path.join(MODEL_DIR, name)
        try:
            size = os.path.getsize(path)
        except OSError:
            return self.send(404, "not found\n", "text/plain; charset=utf-8")
        start, end = 0, size - 1
        m = re.match(r"^bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if m:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def jsend(self, code, obj):
        self.send(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def member(self):
        name = member_of(self.headers.get("X-Key", ""))
        if not name:
            raise Refuse(403, "sign in needed")
        return name

    def may_run_tournament(self, name):
        """The owner, or an agent whose entry in agents.json has the tournament right."""
        agent = agent_of(self.headers.get("X-Key", ""))
        return name == OWNER or bool(agent and agent["tournament"])

    def body_json(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise Refuse(400, "bad request")
        if n > MAX_BODY:
            raise Refuse(413, "the request is too large")
        try:
            req = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except ValueError:
            raise Refuse(400, "the body is not valid JSON")
        if not isinstance(req, dict):
            raise Refuse(400, "the body must be a JSON object")
        return req

    def answer(self, method):
        """Every request passes here, so a bad one never stops the server."""
        try:
            u = urllib.parse.urlparse(self.path)
            path = u.path.rstrip("/") or "/"
            query = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            if method == "GET":
                self.get(path, query)
            else:
                self.post(path)
        except Refuse as e:
            try:
                self.jsend(e.code, {"error": e.msg})
            except ConnectionError:         # the asker has gone; nothing to tell and nothing wrong
                pass
        except ConnectionError:
            pass
        except Exception as e:
            error("request %s %s: %r" % (method, self.path[:80], e))
            try:
                self.jsend(500, {"error": "server error: %s" % (str(e)[:200] or repr(e))})
            except Exception:
                pass

    def do_GET(self):
        self.answer("GET")

    def do_POST(self):
        self.answer("POST")

    def do_HEAD(self):
        self.answer("GET")

    def get(self, path, query):
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if path == "/phone" and self.path.split("?")[0].endswith("/"):
            # the page's links are relative, so "phone/" would look for everything one level down
            self.send_response(302)
            self.send_header("Location", "../phone")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if path in ("/phone", "/phone.html"):
            with open(os.path.join(HERE, "phone.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8", isolate=True)
        if path.startswith("/models/"):
            return self.send_model(path[len("/models/"):])
        if path.startswith("/lib/"):
            hit = static_file(path[len("/lib/"):])
            if hit is None:
                return self.send(404, "not found\n", "text/plain; charset=utf-8")
            return self.send(200, hit[0], hit[1], isolate=True, keep=True)
        if path == "/status":
            return self.send(200, status_text(), "text/plain; charset=utf-8")
        if path == "/api/state":
            return self.jsend(200, state_view())
        if path == "/api/tournament":
            return self.jsend(200, tour_view(full=query.get("full") == "1"))
        if path == "/api/tournament/saved":
            return self.jsend(200, tour_saved(query.get("name")))
        if not path.startswith("/api/"):
            return self.send(404, "not found\n", "text/plain; charset=utf-8")
        name = self.member()
        if path == "/api/me":
            p = sim_of(name)
            return self.jsend(200, {"name": name, "owner": name == OWNER,
                                    "agent": bool(agent_of(self.headers.get("X-Key", ""))),
                                    "member": p.owner,
                                    "phone": phone_view(p)})
        if path == "/api/jobs":
            return self.jsend(200, {"jobs": recent_jobs()})
        if path == "/api/room":
            return self.jsend(200, room_view())
        if path == "/api/room/sample":
            return self.jsend(200, live_sample())
        if path == "/api/feedback":
            if not self.may_run_tournament(name):
                raise Refuse(403, "only %s can do this" % OWNER)
            return self.jsend(200, {"feedback": read_feedback()})
        if path.startswith("/api/job/"):
            job = find_job(path[len("/api/job/"):])
            if not job:
                raise Refuse(404, "no such job")
            try:
                since = max(0, int(query.get("since", 0)))
            except ValueError:
                raise Refuse(400, "since must be a whole number")
            return self.jsend(200, job_view(job, since, name))
        raise Refuse(404, "not found")

    def post(self, path):
        if not path.startswith("/api/"):
            return self.send(404, "not found\n", "text/plain; charset=utf-8")
        name = self.member()
        req = self.body_json()
        if path == "/api/ask":
            kind, q, docs, cons = check_ask(req)
            with lock:
                mine = sum(1 for j in jobs.values() if j["member"] == name and j["status"] == "waiting")
            if mine >= MAX_WAITING:
                raise Refuse(429, "you already have %d jobs waiting" % mine)
            job = new_job(name, kind, q, docs, cons)
            if not models_ready():
                warm()
            return self.jsend(200, {"id": job["id"]})
        if path == "/api/phone/join":
            return self.jsend(200, phone_join(name, req))
        if path in ("/api/phone/next", "/api/phone/done", "/api/phone/beat", "/api/phone/leave"):
            return self.jsend(200, phone_call(req, path.rsplit("/", 1)[1]))
        if path == "/api/room/ask":
            req = dict(req, constitution=None)
            if req.get("kind") is None:
                req["kind"] = "read" if req.get("docs") else "opinion"
            kind, q, docs, _ = check_ask(req)
            with lock:
                mine = sum(1 for j in jobs.values() if j["member"] == name and j["status"] == "waiting")
            if mine >= MAX_WAITING:
                raise Refuse(429, "you already have %d jobs waiting" % mine)
            if not room().population():
                raise Refuse(409, "there is no phone in the room")
            return self.jsend(200, {"id": new_live_job(name, kind, q, docs, house=req.get("house", True) is not False)["id"]})
        if path == "/api/chat":
            # For agents only: raw calls to the phone-size models, so that experiments can be
            # driven from outside without a new deploy. {"calls": [{model, messages,
            # max_tokens, seed, temperature}, ...]} (at most 16), answered in the same order.
            if not agent_of(self.headers.get("X-Key", "")):
                raise Refuse(403, "agents only")
            calls = req.get("calls")
            if not isinstance(calls, list) or not 1 <= len(calls) <= 16:
                raise Refuse(400, "calls must be a list of 1 to 16 calls")
            if not models_ready():
                warm()
                raise Refuse(503, "the models are waking up; try again soon")
            return self.jsend(200, {"replies": chat_calls(calls)})
        if path == "/api/warm":
            warm()
            with lock:
                return self.jsend(200, {"models": {mid: s["phase"] for mid, s in servers.items()}})
        m = re.match(r"^/api/job/([a-f0-9]{12})/stop$", path)
        if m:
            with lock:
                job = jobs.get(m.group(1))
            if not job:
                raise Refuse(404, "no such job, or it ended long ago")
            if not may_stop(name, job):
                raise Refuse(403, "only %s may stop this job" % job["member"])
            with lock:
                job["stop"] = True
                waiting = job["status"] == "waiting"
                if waiting:
                    job["status"] = "stopped"  # out of the queue at once
            if waiting:
                finish(job, "stopped")
            return self.jsend(200, {"ok": True, "status": job["status"]})
        if path == "/api/feedback":
            return self.jsend(200, add_feedback(name, req))
        if path in ("/api/tournament/start", "/api/tournament/stop", "/api/tournament/queue"):
            if not self.may_run_tournament(name):
                raise Refuse(403, "only %s can do this" % OWNER)
            if path.endswith("start"):
                tour_start(req)
            elif path.endswith("queue"):
                tour_enqueue(req)
            else:
                with lock:
                    tour["stop"] = True
                with gate:
                    gate.notify_all()
            return self.jsend(200, {"ok": True, "running": tour["running"]})
        raise Refuse(404, "not found")

    def log_message(self, fmt, *args):
        pass


def make_server(port):
    """Set everything up and return the HTTP server (not yet serving). Port 0: any free port."""
    os.makedirs(JOBS_DIR, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    state["port"] = httpd.server_address[1]
    init_servers(state["port"])
    load_jobs()
    load_feedback()
    threading.Thread(target=runner, daemon=True).start()
    threading.Thread(target=live_runner, daemon=True).start()
    if not FAKE:
        threading.Thread(target=keeper, daemon=True).start()
    return httpd


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 6201
    httpd = make_server(port)
    print("nahil on 127.0.0.1:%d, data in %s%s" % (port, DATA, ", fake models" if FAKE else ""), flush=True)
    httpd.serve_forever()
