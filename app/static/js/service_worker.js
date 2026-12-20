// Service worker for offline maps and cached facilities (US 3.4).

const CACHE_NAME = "responza-offline-v1";

self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key !== CACHE_NAME)
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

function isTileRequest(url) {
  return url.hostname === "tile.openstreetmap.org";
}

function isAssetRequest(url) {
  return (
    url.hostname === "unpkg.com" ||
    (url.origin === self.location.origin &&
      (url.pathname.startsWith("/static/") ||
        url.pathname === "/sw.js"))
  );
}

async function cacheFirst(request) {
  const cache = await caches.open(CACHE_NAME);
  const cached = await cache.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response && response.ok) {
    cache.put(request, response.clone());
  }
  return response;
}

async function networkFirst(request, fallbackUrl) {
  const cache = await caches.open(CACHE_NAME);
  try {
    const response = await fetch(request);
    if (response && response.ok) {
      cache.put(request, response.clone());
    }
    return response;
  } catch (error) {
    const cached = await cache.match(request);
    if (cached) return cached;
    if (fallbackUrl) {
      const fallback = await cache.match(fallbackUrl);
      if (fallback) return fallback;
    }
    throw error;
  }
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);

  if (isTileRequest(url) || isAssetRequest(url)) {
    event.respondWith(cacheFirst(request));
    return;
  }

  if (url.origin === self.location.origin) {
    if (request.mode === "navigate") {
      event.respondWith(
        networkFirst(request, `${self.location.origin}/map/offline`)
      );
      return;
    }
    if (url.pathname.startsWith("/map/offline/api/")) {
      event.respondWith(networkFirst(request));
      return;
    }
    event.respondWith(networkFirst(request));
  }
});

async function cacheUrls(urls) {
  const cache = await caches.open(CACHE_NAME);
  let cached = 0;
  let failed = 0;
  for (const url of urls) {
    try {
      const existing = await cache.match(url);
      if (existing) {
        cached += 1;
        continue;
      }
      const response = await fetch(url, { mode: "cors" });
      if (!response || !response.ok) {
        failed += 1;
        continue;
      }
      await cache.put(url, response);
      cached += 1;
    } catch (_error) {
      failed += 1;
    }
  }
  return { cached, failed };
}

self.addEventListener("message", (event) => {
  const data = event.data || {};
  if (data.type !== "CACHE_URLS") return;

  event.waitUntil(
    cacheUrls(data.urls || []).then((result) => {
      if (event.ports && event.ports[0]) {
        event.ports[0].postMessage(result);
      }
    })
  );
});
