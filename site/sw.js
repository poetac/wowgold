/* Goblin Ledger service worker: the dashboard stays readable on a walk with no signal.
   App shell (page, style, script, icons, fonts): cache first, in a cache named after the shell's version, so a new
   deploy of the shell installs a new cache and the old one is deleted when the new worker takes over.
   Data (data/*.json): network first, so online he always sees the newest; with no network (or no answer in a few
   seconds) the last good copy is served, marked with the time it was saved so the page can say so.
   Only good answers (HTTP 2xx, same origin or CORS) are ever stored. Turn it off with ?sw=off (see app.js). */
"use strict";

const VERSION = "dev";                               // site.copy_static writes a hash of the shell files here
const PREFIX = "goblin-ledger-";
const SHELL = `${PREFIX}shell-${VERSION}`;
const DATA = `${PREFIX}data-v1`;                     // kept across shell versions: the last copy survives a deploy
const FONTS = `${PREFIX}fonts-v1`;
const DATA_TIMEOUT_MS = 6000;                        // a weak signal that hangs is treated like no signal
const SAVED_AT = "x-goblin-saved-at";                // when the stored copy arrived (ISO time)
const FROM_CACHE = "x-goblin-from-cache";            // set on an answer served from the store instead of the network

const SCOPE = new URL(self.registration.scope);
const at = rel => new URL(rel, SCOPE).href;
const SHELL_FILES = ["./", "index.html", "style.css", "app.js", "manifest.webmanifest", "assets/coin.svg",
  "assets/icons/icon-192.png", "assets/icons/icon-512.png", "assets/icons/icon-maskable-512.png",
  "assets/icons/apple-touch-icon.png"].map(at);
const FONT_HOSTS = ["fonts.googleapis.com", "fonts.gstatic.com"];

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(SHELL);
    // fetch each file fresh (not from the HTTP cache) and store only good answers; one missing icon must not
    // keep the whole worker from installing
    await Promise.all(SHELL_FILES.map(async url => {
      try {
        const r = await fetch(url, { cache: "reload" });
        if (r.ok) await cache.put(url, r);
      } catch (e) { /* offline at install: the next visit fills it */ }
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const keep = new Set([SHELL, DATA, FONTS]);
    for (const k of await caches.keys()) if (k.startsWith(PREFIX) && !keep.has(k)) await caches.delete(k);
    await self.clients.claim();
  })());
});

const good = r => r && r.ok && (r.type === "basic" || r.type === "cors" || r.type === "default");

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === SCOPE.origin) {
    if (!url.href.startsWith(SCOPE.href)) return;
    const path = url.pathname.slice(SCOPE.pathname.length);
    if (path.startsWith("data/") && path.endsWith(".json")) return event.respondWith(dataFirst(req, url));
    if (req.mode === "navigate" && (path === "" || path === "index.html")) return event.respondWith(shellFirst(req, at("./")));
    const key = url.origin + url.pathname;
    if (SHELL_FILES.includes(key)) return event.respondWith(shellFirst(req, key));
    return;                                          // the addon file and anything else: straight to the network
  }
  if (FONT_HOSTS.includes(url.hostname)) event.respondWith(fontFirst(req));
});

// Cache first; on a miss fetch it and store it (only a good answer).
async function shellFirst(req, key) {
  const cache = await caches.open(SHELL);
  const hit = await cache.match(key);
  if (hit) return hit;
  try {
    const r = await fetch(req);
    if (good(r)) await cache.put(key, r.clone());
    return r;
  } catch (e) {
    return (key === at("./") && await cache.match(at("index.html"))) || Response.error();
  }
}

async function fontFirst(req) {
  const cache = await caches.open(FONTS);
  const hit = await cache.match(req);
  if (hit) return hit;
  try {
    const r = await fetch(req);
    if (good(r)) await cache.put(req, r.clone());
    return r;
  } catch (e) {
    return Response.error();
  }
}

// Network first. The store's key drops the query (the page adds ?v=<time> to step past the HTTP cache).
async function dataFirst(req, url) {
  const key = url.origin + url.pathname;
  const cache = await caches.open(DATA);
  const network = fetch(req).then(async r => {
    if (!good(r)) return r;                          // an error answer is passed on, never stored
    const body = await r.clone().arrayBuffer();
    const headers = new Headers(r.headers);
    headers.set(SAVED_AT, new Date().toISOString());
    await cache.put(key, new Response(body, { status: r.status, statusText: r.statusText, headers }));
    return r;
  });
  const fromCache = async () => {
    const hit = await cache.match(key);
    if (!hit) return null;
    const headers = new Headers(hit.headers);
    headers.set(FROM_CACHE, "1");
    return new Response(await hit.arrayBuffer(), { status: hit.status, statusText: hit.statusText, headers });
  };
  let timer;
  const slow = new Promise(resolve => { timer = setTimeout(() => resolve("slow"), DATA_TIMEOUT_MS); });
  try {
    const first = await Promise.race([network, slow]);
    if (first !== "slow") {
      // a server error with a good copy on hand: show the copy (a 404 stays a 404: the page says it has no data)
      if (first.status >= 500) return (await fromCache()) || first;
      return first;
    }
    const copy = await fromCache();                  // no answer in time: the copy now, the network keeps filling the store
    if (copy) { network.catch(() => {}); return copy; }
    return await network;
  } catch (e) {
    return (await fromCache()) || Response.error();
  } finally {
    clearTimeout(timer);
  }
}
