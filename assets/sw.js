// Benefits Agent service worker: makes the app installable ("Add to Home Screen").
// Answers and applications always come live from the server; only the app's look
// (icons, styles) is kept for a fast start. Offline, you get a short note.
const CACHE = "benefits-agent-v1";
const SHELL = ["/styles.css", "/icons/icon-192.png", "/icons/icon-512.png", "/manifest.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (SHELL.includes(url.pathname)) {
    e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request)));
    return;
  }
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).catch(() => new Response(
      "<meta name=viewport content='width=device-width'><body style='font-family:system-ui;padding:24px'>" +
      "<h2>You're offline</h2><p>Benefits Agent needs a connection. For help now, call 2-1-1.</p>",
      { headers: { "Content-Type": "text/html" } })));
  }
});
