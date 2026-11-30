/* Waraq service worker: app shell offline, never cache private result pages. */
const CACHE = "waraq-v3";
const SHELL = [
  "/", "/static/styles.css", "/static/pwa.js", "/static/app.js", "/static/grader.js",
  "/static/exam.js", "/static/result.js", "/static/teacher.js", "/static/offline.html",
  "/static/icons/icon-192.png", "/static/icons/icon-512.png", "/manifest.webmanifest"
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  // never store student results, teacher dashboards or API answers in the cache
  if (url.pathname.startsWith("/r/") || url.pathname.startsWith("/t") || url.pathname.startsWith("/api/")) {
    return;
  }
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      }).catch(() => caches.match(req).then((hit) => hit || caches.match("/static/offline.html")))
    );
    return;
  }
  // network first so a deploy is visible on the next load; the cache still covers offline
  event.respondWith(
    fetch(req).then((res) => {
      if (res && res.ok) caches.open(CACHE).then((c) => c.put(req, res.clone())).catch(() => {});
      return res;
    }).catch(() => caches.match(req).then((hit) => hit || caches.match("/static/offline.html")))
  );
});
