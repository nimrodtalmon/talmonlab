"""bench: a careful, one-off speed test of a local LLM on this server's CPUs.

Python standard library only. Serves a plain-text status page at /bench/.
Steps (once; the result is kept, so a restart does not run it again):
  1. download llama.cpp's Windows CPU build (latest release) and one GGUF model,
  2. run llama-bench at below-normal priority, at 24 and 48 threads,
  3. all along, a watchdog samples temperature, load, CPU performance, free memory,
     free disk and whether /lab still answers, and stops everything if a limit is crossed.
Temporary: remove from apps.json once the numbers are read.
"""
import datetime
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

MODEL_REPO = "ggml-org/Qwen3.6-35B-A3B-GGUF"
MODEL_QUANT = "Q4_K_M"
THREADS = "24,48"
DATA = "D:\\bench-data" if os.path.isdir("D:\\") else "C:\\sites\\bench-data"

# Limits: crossing any one stops the run.
MAX_TEMP_C = 85.0          # any thermal zone above this
MIN_FREE_RAM_GB = 64.0     # free physical memory
MIN_FREE_DISK_GB = 100.0   # free space on the data drive
MAX_BENCH_MIN = 25.0       # wall time of llama-bench
LAB_SLOW_S = 8.0           # /lab answering slower than this...
LAB_SLOW_TIMES = 3         # ...this many samples in a row
SAMPLE_EVERY_S = 10

state = {"phase": "starting", "started": None, "abort": None, "result": None,
         "samples": [], "notes": []}
lock = threading.Lock()
stop = threading.Event()
bench_proc = None


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def note(msg):
    with lock:
        state["notes"].append("%s  %s" % (now(), msg))
    print(now(), msg, flush=True)


def set_phase(p):
    with lock:
        state["phase"] = p
    note("phase: " + p)


PS_SAMPLE = r"""
$ErrorActionPreference = 'SilentlyContinue'
$t = @(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature | ForEach-Object { [math]::Round($_.CurrentTemperature/10 - 273.15, 1) })
if ($t.Count -eq 0) { $t = @((Get-Counter '\Thermal Zone Information(*)\Temperature').CounterSamples | ForEach-Object { [math]::Round($_.CookedValue - 273.15, 1) }) }
$load = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
$perf = ((Get-Counter '\Processor Information(_Total)\% Processor Performance').CounterSamples | Select-Object -First 1).CookedValue
$free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
@{ temps = $t; load = $load; perf = [math]::Round($perf, 0); free_gb = [math]::Round($free / 1MB, 1) } | ConvertTo-Json -Compress
"""


def sample():
    s = {"time": now()}
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                              "-Command", PS_SAMPLE], capture_output=True, text=True, timeout=40)
        s.update(json.loads(out.stdout.strip() or "{}"))
    except Exception as e:
        s["error"] = repr(e)
    try:
        s["disk_free_gb"] = round(shutil.disk_usage(DATA).free / 2**30, 1)
    except Exception:
        s["disk_free_gb"] = None
    t0 = time.time()
    try:
        urllib.request.urlopen("http://127.0.0.1:4101/", timeout=LAB_SLOW_S + 2).read(256)
        s["lab_s"] = round(time.time() - t0, 2)
    except Exception as e:
        s["lab_s"] = None
        s["lab_err"] = type(e).__name__
    return s


def abort(reason):
    with lock:
        if state["abort"] is None:
            state["abort"] = "%s  %s" % (now(), reason)
    note("ABORT: " + reason)
    stop.set()
    if bench_proc and bench_proc.poll() is None:
        bench_proc.kill()


def watchdog(lab_ok_at_start):
    slow = 0
    while not stop.is_set():
        s = sample()
        with lock:
            state["samples"].append(s)
            state["samples"] = state["samples"][-60:]
        temps = [x for x in (s.get("temps") or []) if isinstance(x, (int, float)) and 0 < x < 150]
        if temps and max(temps) > MAX_TEMP_C:
            abort("temperature %.1f C above %.0f C" % (max(temps), MAX_TEMP_C))
        if s.get("free_gb") is not None and s["free_gb"] < MIN_FREE_RAM_GB:
            abort("free memory %.1f GB below %.0f GB" % (s["free_gb"], MIN_FREE_RAM_GB))
        if s.get("disk_free_gb") is not None and s["disk_free_gb"] < MIN_FREE_DISK_GB:
            abort("free disk %.1f GB below %.0f GB" % (s["disk_free_gb"], MIN_FREE_DISK_GB))
        if lab_ok_at_start:
            if s.get("lab_s") is None or s["lab_s"] > LAB_SLOW_S:
                slow += 1
                if slow >= LAB_SLOW_TIMES:
                    abort("/lab slow or down %d samples in a row" % slow)
            else:
                slow = 0
        stop.wait(SAMPLE_EVERY_S)


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "talmonlab-bench"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def download(url, path):
    have = os.path.getsize(path) if os.path.exists(path) else 0
    req = urllib.request.Request(url, headers={"User-Agent": "talmonlab-bench"})
    if have:
        req.add_header("Range", "bytes=%d-" % have)
    with urllib.request.urlopen(req, timeout=120) as r:
        if have and r.status != 206:
            have = 0
        total = have + int(r.headers.get("Content-Length") or 0)
        with open(path, "ab" if have else "wb") as f:
            done, last = have, 0
            while not stop.is_set():
                buf = r.read(8 * 2**20)
                if not buf:
                    break
                f.write(buf)
                done += len(buf)
                if time.time() - last > 15:
                    last = time.time()
                    set_phase("downloading %s: %.1f of %.1f GB" % (
                        os.path.basename(path), done / 2**30, total / 2**30))
    if stop.is_set():
        raise RuntimeError("stopped during download")


def run():
    global bench_proc
    os.makedirs(DATA, exist_ok=True)
    done_file = os.path.join(DATA, "result.txt")
    if os.path.exists(done_file):
        with lock:
            state["result"] = open(done_file, encoding="utf-8").read()
        set_phase("done earlier (kept result)")
        return
    with lock:
        state["started"] = now()
    first = sample()
    lab_ok = first.get("lab_s") is not None
    if not [x for x in (first.get("temps") or []) if isinstance(x, (int, float)) and 0 < x < 150]:
        note("no temperature sensor readable from Windows; relying on the server's own thermal "
             "protection, below-normal priority and the other limits")
    note("/lab answers at start: %s" % lab_ok)
    threading.Thread(target=watchdog, args=(lab_ok,), daemon=True).start()
    try:
        # 1. llama.cpp, Windows CPU build
        bindir = os.path.join(DATA, "llama")
        exe = None
        for root, _, files in os.walk(bindir):
            if "llama-bench.exe" in files:
                exe = os.path.join(root, "llama-bench.exe")
        if not exe:
            set_phase("finding llama.cpp release")
            rel, asset = None, None
            for r in get_json("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30"):
                for a in r.get("assets", []):
                    n = a["name"].lower()
                    if "win" in n and "cpu" in n and "x64" in n and n.endswith(".zip"):
                        rel, asset = r, a
                        break
                if asset:
                    break
            if not asset:
                raise RuntimeError("no Windows CPU x64 zip in the last 30 llama.cpp releases")
            note("llama.cpp %s, %s" % (rel["tag_name"], asset["name"]))
            z = os.path.join(DATA, asset["name"])
            download(asset["browser_download_url"], z)
            zipfile.ZipFile(z).extractall(bindir)
            for root, _, files in os.walk(bindir):
                if "llama-bench.exe" in files:
                    exe = os.path.join(root, "llama-bench.exe")
        if not exe:
            raise RuntimeError("llama-bench.exe not found in the release")
        # 2. the model (one or more parts)
        set_phase("finding model files")
        info = get_json("https://huggingface.co/api/models/" + MODEL_REPO)
        files = sorted(s["rfilename"] for s in info["siblings"]
                       if MODEL_QUANT in s["rfilename"] and s["rfilename"].endswith(".gguf")
                       and "mmproj" not in s["rfilename"])
        if not files:
            raise RuntimeError("no %s file in %s" % (MODEL_QUANT, MODEL_REPO))
        note("model files: " + ", ".join(files))
        mdir = os.path.join(DATA, "models")
        os.makedirs(mdir, exist_ok=True)
        for fn in files:
            path = os.path.join(mdir, os.path.basename(fn))
            download("https://huggingface.co/%s/resolve/main/%s" % (MODEL_REPO, fn), path)
        model = os.path.join(mdir, os.path.basename(files[0]))
        # 3. the benchmark, below normal priority, under the watchdog
        set_phase("running llama-bench")
        cmd = [exe, "-m", model, "-t", THREADS, "-p", "512", "-n", "128", "-r", "2", "-o", "md"]
        note("command: " + " ".join(cmd))
        flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
        bench_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      text=True, creationflags=flags)
        try:
            out, _ = bench_proc.communicate(timeout=MAX_BENCH_MIN * 60)
        except subprocess.TimeoutExpired:
            abort("llama-bench ran over %.0f minutes" % MAX_BENCH_MIN)
            out, _ = bench_proc.communicate()
        table = "\n".join(l for l in out.splitlines() if l.startswith("|"))
        result = "model %s %s\ncommand %s\n\n%s\n" % (MODEL_REPO, MODEL_QUANT, " ".join(cmd),
                                                     table or out[-4000:])
        if state["abort"]:
            result = "STOPPED: %s\n\n%s" % (state["abort"], result)
        with lock:
            state["result"] = result
        with open(done_file, "w", encoding="utf-8") as f:
            f.write(result)
        set_phase("stopped" if state["abort"] else "done")
    except Exception as e:
        if not state["abort"]:
            abort("error: %r" % (e,))
        set_phase("stopped")
    finally:
        time.sleep(SAMPLE_EVERY_S * 3)  # a few samples of the cool-down
        stop.set()


def page():
    with lock:
        lines = ["bench on talmonlab  (%s)" % now(), "",
                 "phase:   " + state["phase"],
                 "started: %s" % state["started"],
                 "stopped: %s" % (state["abort"] or "no"),
                 "limits:  temp<=%.0fC, free RAM>=%.0fGB, free disk>=%.0fGB, bench<=%.0fmin, /lab<%.0fs"
                 % (MAX_TEMP_C, MIN_FREE_RAM_GB, MIN_FREE_DISK_GB, MAX_BENCH_MIN, LAB_SLOW_S), ""]
        if state["result"]:
            lines += ["== result", state["result"], ""]
        lines.append("== samples (newest last): temps C | load % | perf % | free RAM GB | free disk GB | /lab s")
        for s in state["samples"][-30:]:
            lines.append("%s  %s | %s | %s | %s | %s | %s" % (
                s.get("time"), s.get("temps"), s.get("load"), s.get("perf"),
                s.get("free_gb"), s.get("disk_free_gb"), s.get("lab_s")))
        lines += ["", "== notes"] + state["notes"][-40:]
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
    threading.Thread(target=run, daemon=True).start()
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
