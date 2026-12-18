// Nord Live works offline (for gigs in flight mode): the page is fetched fresh when online, everything else from the cache.
const CACHE = "nordlive-v13";
const CORE = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener("fetch", e => {
  const req = e.request; if(req.method !== "GET") return;
  if(/app-version\.json|\.apk$/.test(req.url)) return;          // always fresh from the network
  const page = req.mode === "navigate";
  e.respondWith(page
    ? fetch(req).then(r => { const c = r.clone(); caches.open(CACHE).then(x => x.put("./", c)); return r; }).catch(() => caches.match("./"))
    : caches.match(req).then(hit => hit || fetch(req).then(r => { if(r.ok || r.type === "opaque"){ const c = r.clone(); caches.open(CACHE).then(x => x.put(req, c)); } return r; })));
});
