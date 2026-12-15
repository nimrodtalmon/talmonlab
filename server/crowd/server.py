"""Crowd: a live wisdom-of-crowds guess for talks (phones guess a number, the slide shows median and mean).

Python standard library only. Run:  python server.py 6101
Environment: DATA (folder for guesses.json; default ./data).
Phones open /crowd/?r=<round>; the slide reads /crowd/api/stats?r=<round> and /crowd/api/values?r=<round>
(all guesses, in the order they arrived; CORS open).
"""
import json, os, re, sys, threading, statistics
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA", os.path.join(HERE, "data"))
os.makedirs(DATA, exist_ok=True)
FILE = os.path.join(DATA, "guesses.json")
LOCK = threading.Lock()
ROUND = re.compile(r"^[a-z0-9-]{1,40}$")
MAX_ROUNDS, MAX_GUESSES = 300, 3000


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(d):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, FILE)


DB = load()


def stats(r):
    vals = list(DB.get(r, {}).values())
    if not vals:
        return {"n": 0}
    return {"n": len(vals), "median": statistics.median(vals), "mean": sum(vals) / len(vals)}


class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def js(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False))

    def query(self):
        q = {}
        if "?" in self.path:
            for kv in self.path.split("?", 1)[1].split("&"):
                k, _, v = kv.partition("=")
                q[k] = v
        return q

    def do_OPTIONS(self):
        self.send(204, b"")

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), encoding="utf-8") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        elif p == "/jar.svg":
            with open(os.path.join(HERE, "jar.svg"), encoding="utf-8") as f:
                self.send(200, f.read(), "image/svg+xml")
        elif p == "/api/values":
            r = self.query().get("r", "")
            if not ROUND.match(r):
                return self.js({"error": "bad round"}, 400)
            with LOCK:
                self.js({"values": list(DB.get(r, {}).values())})
        elif p == "/api/stats":
            r = self.query().get("r", "")
            if not ROUND.match(r):
                return self.js({"error": "bad round"}, 400)
            with LOCK:
                self.js(stats(r))
        else:
            self.send(404, "not found", "text/plain")

    def do_POST(self):
        if self.path.split("?")[0] != "/api/guess":
            return self.js({"error": "not found"}, 404)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(min(n, 2000)) or b"{}")
            r, t, v = str(req.get("r", "")), str(req.get("t", ""))[:40], int(req.get("v"))
        except (ValueError, TypeError, AttributeError):
            return self.js({"error": "bad request"}, 400)
        if not ROUND.match(r) or not t or not 1 <= v <= 100000:
            return self.js({"error": "bad request"}, 400)
        with LOCK:
            if r not in DB and len(DB) >= MAX_ROUNDS:
                return self.js({"error": "full"}, 429)
            g = DB.setdefault(r, {})
            if t not in g and len(g) >= MAX_GUESSES:
                return self.js({"error": "full"}, 429)
            g[t] = v
            save(DB)
            self.js({"ok": True})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 6101
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
