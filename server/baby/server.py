"""Baby names: a shared list of possible names.

Python standard library only. Run:  python server.py 5801
Environment: DATA (folder for names.json; default ./data).
"""
import json, os, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA", os.path.join(HERE, "data"))
os.makedirs(DATA, exist_ok=True)
FILE = os.path.join(DATA, "names.json")
LOCK = threading.Lock()


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save(names):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(names, f, ensure_ascii=False, indent=1)
    os.replace(tmp, FILE)


class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def js(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), encoding="utf-8") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        elif p == "/api/names":
            with LOCK:
                self.js(load())
        else:
            self.send(404, "not found", "text/plain")

    def do_POST(self):
        p = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(min(n, 10000)) or b"{}")
            name = " ".join(str(req.get("name", "")).split())[:40]
        except (ValueError, AttributeError):
            return self.js({"error": "bad request"}, 400)
        if not name:
            return self.js({"error": "empty"}, 400)
        with LOCK:
            names = load()
            if p == "/api/add":
                if not any(x["name"] == name for x in names):
                    names.append({"name": name, "ts": time.time()})
            elif p == "/api/remove":
                names = [x for x in names if x["name"] != name]
            elif p == "/api/love":
                who = str(req.get("who", ""))[:20]
                for x in names:
                    if x["name"] == name and who:
                        loves = set(x.get("loves", []))
                        loves.symmetric_difference_update({who})
                        x["loves"] = sorted(loves)
            else:
                return self.js({"error": "not found"}, 404)
            save(names)
            self.js(names)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5801
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
