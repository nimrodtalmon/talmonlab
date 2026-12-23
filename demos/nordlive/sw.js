// Nord Live works offline (for gigs in flight mode): the page is fetched fresh when online, everything else from the cache.
const CACHE = "nordlive-v18";
const CORE = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
// "no-cache" / "reload": ask the server itself; otherwise the phone may answer with an old copy of the page for hours
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE.map(u => new Request(u, {cache:"reload"}))))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil((async () => {
  const old = (await caches.keys()).filter(k => k !== CACHE);
  await Promise.all(old.map(k => caches.delete(k)));
  await self.clients.claim();
  // up to v17 an open page could be such an old copy: load it again, once
  if(old.some(k => +(k.match(/^nordlive-v(\d+)$/) || [])[1] < 18)) for(const c of await self.clients.matchAll({type:"window"})) c.navigate(c.url).catch(() => {});
})()); });
self.addEventListener("fetch", e => {
  const req = e.request; if(req.method !== "GET") return;
  if(/app-version\.json|\.apk$/.test(req.url)) return;          // always fresh from the network
  const page = req.mode === "navigate";
  e.respondWith(page
    ? fetch(req.url, {cache:"no-cache"}).then(r => { if(r.ok){ const c = r.clone(); caches.open(CACHE).then(x => x.put("./", c)); } return r; }).catch(() => caches.match("./"))
    : caches.match(req).then(hit => hit || fetch(req).then(r => { if(r.ok || r.type === "opaque"){ const c = r.clone(); caches.open(CACHE).then(x => x.put(req, c)); } return r; })));
});
