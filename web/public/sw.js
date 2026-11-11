// Examutor service worker (installable app, docs/product/PWA.md).
//
// Safety rules, in order:
//  1. Never touch the API (/api/), videos, sign-in or anything that is not a plain same-origin GET.
//     Account data, answers, scores and exam state always come live from the server; the exam
//     clock is the server's (CLAUDE.md invariant 5) and is never served from a cache.
//  2. Never store a page (HTML) except the public /offline page. A page that fails to load
//     because the device is offline gets /offline instead, which explains what still works.
//  3. Build files under /_next/static/ have a content hash in their name, so a cached copy can
//     never be stale: those, the icons and the fonts are served from the cache first.
// Offline flashcards keep their own small copy in the page's storage (web/lib/offline-cards.ts),
// cleared on sign-out, never in this cache.

const VERSION = "v1";
const STATIC = `examutor-static-${VERSION}`;
const PAGES = `examutor-offline-${VERSION}`;
const OFFLINE_URL = "/offline";
const MAX_STATIC = 400;

// Fetch /offline and every script, style and font it needs, so it opens with no network.
async function cacheOfflinePage() {
  const res = await fetch(OFFLINE_URL, { cache: "no-store", credentials: "same-origin" });
  if (!res.ok) return;
  const html = await res.clone().text();
  await (await caches.open(PAGES)).put(OFFLINE_URL, res);
  const assets = new Set();
  for (const m of html.matchAll(/(?:src|href)="(\/(?:_next\/static|icons)\/[^"]+)"/g)) assets.add(m[1].replace(/&amp;/g, "&"));
  const cache = await caches.open(STATIC);
  await Promise.all([...assets].map(async (url) => {
    if (await cache.match(url)) return;
    try {
      const r = await fetch(url, { credentials: "same-origin" });
      if (r.ok) await cache.put(url, r);
    } catch {
      // One missing file must not stop the install; the page loads it later when online.
    }
  }));
}

self.addEventListener("install", (event) => {
  event.waitUntil(cacheOfflinePage().catch(() => undefined).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keep = new Set([STATIC, PAGES]);
    for (const name of await caches.keys()) {
      if (name.startsWith("examutor-") && !keep.has(name)) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

// The page asks for a fresh /offline after each new build, and to forget everything on sign-out.
self.addEventListener("message", (event) => {
  const type = event.data && event.data.type;
  if (type === "refresh-offline") event.waitUntil(cacheOfflinePage().catch(() => undefined));
  if (type === "clear") {
    event.waitUntil((async () => {
      for (const name of await caches.keys()) if (name.startsWith("examutor-")) await caches.delete(name);
      await cacheOfflinePage().catch(() => undefined);
    })());
  }
});

async function trim(cache) {
  const keys = await cache.keys();
  for (const req of keys.slice(0, Math.max(0, keys.length - MAX_STATIC))) await cache.delete(req);
}

async function cacheFirst(request) {
  const cache = await caches.open(STATIC);
  const hit = await cache.match(request);
  if (hit) return hit;
  const res = await fetch(request);
  if (res.ok && res.type === "basic") {
    await cache.put(request, res.clone());
    void trim(cache);
  }
  return res;
}

async function pageOrOffline(request) {
  try {
    return await fetch(request);
  } catch (err) {
    const offline = await (await caches.open(PAGES)).match(OFFLINE_URL);
    if (offline) return offline;
    throw err;
  }
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  const path = url.pathname;
  if (path.startsWith("/api/") || path.startsWith("/videos/")) return; // rule 1: always live

  if (request.mode === "navigate") {
    event.respondWith(pageOrOffline(request)); // rule 2: network only, /offline as the fallback
    return;
  }
  if (path.startsWith("/_next/static/") || path.startsWith("/icons/")) {
    event.respondWith(cacheFirst(request)); // rule 3
  }
  // Everything else (images, RSC data, manifest, sw.js itself) goes to the network as normal.
});
