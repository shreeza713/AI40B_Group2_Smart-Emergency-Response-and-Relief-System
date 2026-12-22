// Offline maps and cached hospital/shelter information (US 3.4).

document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("offline-map-root");
  if (!root) return;

  const regionsUrl = root.getAttribute("data-regions-url");
  const bundleUrl = root.getAttribute("data-bundle-url");
  const swUrl = root.getAttribute("data-sw-url");
  const pageUrl = root.getAttribute("data-page-url");

  const regionSelect = document.getElementById("region-select");
  const downloadBtn = document.getElementById("download-region");
  const statusEl = document.getElementById("offline-status");
  const badgeEl = document.getElementById("connection-badge");
  const downloadedEl = document.getElementById("downloaded-regions");
  const facilityListEl = document.getElementById("facility-list");
  const locateBtn = document.getElementById("use-my-location");
  const guidanceEl = document.getElementById("navigation-guidance");

  const STORAGE_KEY = "responza.cachedFacilities.v1";
  const TILE_HOST = "https://tile.openstreetmap.org";
  const LEAFLET_CSS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
  const LEAFLET_JS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";

  let map = null;
  let markerLayer = null;
  let markerById = {};
  let userMarker = null;
  let routeLine = null;
  let registration = null;

  const state = {
    regions: [],
    cache: loadCache(),
    currentRegionId: null,
    facilities: [],
    userPosition: null,
    usingCached: false,
  };

  function loadCache() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : {};
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (_error) {
      return {};
    }
  }

  function saveCache() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.cache));
    } catch (_error) {
      // Storage can be full or blocked. The page still works while online.
    }
  }

  function setStatus(text) {
    if (statusEl) statusEl.textContent = text;
  }

  function setGuidance(text) {
    if (guidanceEl) guidanceEl.textContent = text;
  }

  function updateBadge() {
    if (!badgeEl) return;
    const online = navigator.onLine;
    badgeEl.textContent = online ? "Online" : "Offline";
    badgeEl.classList.toggle("pill-green", online);
    badgeEl.classList.toggle("pill-amber", !online);
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDistance(meters) {
    return meters < 1000
      ? `${Math.round(meters)} m`
      : `${(meters / 1000).toFixed(1)} km`;
  }

  function formatTime(iso) {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleString();
  }

  function initMap() {
    if (typeof L === "undefined") {
      const mapEl = document.getElementById("offline-map");
      if (mapEl) {
        mapEl.innerHTML =
          '<div class="omap-empty">Map library is not available. Facility lists still work offline.</div>';
      }
      return;
    }
    map = L.map("offline-map", { zoomControl: true }).setView(
      [27.7172, 85.324],
      12
    );
    L.tileLayer(`${TILE_HOST}/{z}/{x}/{y}.png`, {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);
    markerLayer = L.layerGroup().addTo(map);
  }

  function buildFacilityIcon(facility) {
    return L.divIcon({
      className: "",
      html: `<div class="omap-marker ${escapeHtml(facility.category)}"></div>`,
      iconSize: [16, 16],
      iconAnchor: [8, 8],
      popupAnchor: [0, -8],
    });
  }

  function drawFacilities(facilities) {
    markerById = {};
    if (!map || !markerLayer) return;
    markerLayer.clearLayers();
    const bounds = [];
    facilities.forEach((facility) => {
      const latLng = [facility.lat, facility.lng];
      bounds.push(latLng);
      const marker = L.marker(latLng, { icon: buildFacilityIcon(facility) });
      marker.bindPopup(
        `<strong>${escapeHtml(facility.name)}</strong><br>` +
          `${escapeHtml(facility.category === "shelter" ? "Shelter" : "Hospital")}<br>` +
          `${escapeHtml(facility.address)}`
      );
      marker.addTo(markerLayer);
      markerById[facility.id] = marker;
    });
    if (bounds.length) {
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 15 });
    }
  }

  function haversineMeters(lat1, lng1, lat2, lng2) {
    const toRad = (deg) => (deg * Math.PI) / 180;
    const radius = 6371000;
    const dLat = toRad(lat2 - lat1);
    const dLng = toRad(lng2 - lng1);
    const a =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
    return radius * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  function bearingDegrees(lat1, lng1, lat2, lng2) {
    const toRad = (deg) => (deg * Math.PI) / 180;
    const y = Math.sin(toRad(lng2 - lng1)) * Math.cos(toRad(lat2));
    const x =
      Math.cos(toRad(lat1)) * Math.sin(toRad(lat2)) -
      Math.sin(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.cos(toRad(lng2 - lng1));
    return ((Math.atan2(y, x) * 180) / Math.PI + 360) % 360;
  }

  function compassWord(degrees) {
    const words = [
      "north",
      "north-east",
      "east",
      "south-east",
      "south",
      "south-west",
      "west",
      "north-west",
    ];
    return words[Math.round(degrees / 45) % 8];
  }

  function sortedFacilities() {
    const items = state.facilities.map((facility) => ({ ...facility }));
    if (state.userPosition) {
      const origin = state.userPosition;
      items.forEach((facility) => {
        facility._distance = haversineMeters(
          origin.lat,
          origin.lng,
          facility.lat,
          facility.lng
        );
      });
      items.sort((a, b) => a._distance - b._distance);
    }
    return items;
  }

  function startNavigation(facility) {
    const origin = state.userPosition;
    if (!origin) {
      setGuidance("Turn on location first to get directions to a facility.");
      return;
    }
    const distance = haversineMeters(
      origin.lat,
      origin.lng,
      facility.lat,
      facility.lng
    );
    const bearing = bearingDegrees(
      origin.lat,
      origin.lng,
      facility.lat,
      facility.lng
    );
    const direction = compassWord(bearing);
    setGuidance(
      `Head ${direction} for ${formatDistance(distance)}. ` +
        `Destination: ${facility.name}, ${facility.address}. ` +
        "This is a straight-line guide. Follow local signs and roads."
    );

    if (!map || typeof L === "undefined") return;
    if (routeLine) routeLine.remove();
    if (userMarker) userMarker.remove();
    const originLatLng = [origin.lat, origin.lng];
    const destLatLng = [facility.lat, facility.lng];
    routeLine = L.polyline([originLatLng, destLatLng], {
      color: "#e34a26",
      weight: 4,
      dashArray: "8 7",
    }).addTo(map);
    userMarker = L.marker(originLatLng, {
      icon: L.divIcon({
        className: "",
        html: '<div class="omap-marker you"></div>',
        iconSize: [16, 16],
        iconAnchor: [8, 8],
      }),
    })
      .bindPopup("Your location")
      .addTo(map);
    map.fitBounds([originLatLng, destLatLng], { padding: [40, 40], maxZoom: 15 });
  }

  function renderFacilityList() {
    if (!facilityListEl) return;
    facilityListEl.replaceChildren();

    const facilities = sortedFacilities();
    if (!facilities.length) {
      const empty = document.createElement("p");
      empty.className = "omap-empty";
      empty.textContent =
        "No cached facilities for this region. Download a region while online.";
      facilityListEl.appendChild(empty);
      return;
    }

    facilities.forEach((facility) => {
      const card = document.createElement("article");
      card.className = `omap-facility ${
        facility.category === "shelter" ? "shelter" : "hospital"
      }`;

      const top = document.createElement("div");
      top.className = "omap-facility-top";
      const name = document.createElement("span");
      name.className = "omap-facility-name";
      name.textContent = facility.name;
      const kind = document.createElement("span");
      kind.textContent =
        facility.category === "shelter" ? "Shelter" : "Hospital";
      top.append(name, kind);

      const meta = document.createElement("span");
      meta.className = "omap-facility-meta";
      const distanceText = facility._distance !== undefined
        ? ` · ${formatDistance(facility._distance)} away`
        : "";
      meta.textContent = `${facility.address}${distanceText}`;

      const navBtn = document.createElement("button");
      navBtn.type = "button";
      navBtn.textContent = "Navigate here";
      navBtn.addEventListener("click", () => startNavigation(facility));

      card.append(top, meta, navBtn);
      facilityListEl.appendChild(card);
    });
  }

  function renderBundle(bundle, usingCached) {
    if (!bundle || !bundle.region) return;
    state.currentRegionId = bundle.region.id;
    state.facilities = bundle.facilities || [];
    state.usingCached = usingCached;
    drawFacilities(state.facilities);
    renderFacilityList();
  }

  async function fetchJson(url) {
    const response = await fetch(url, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!response.ok) {
      let message = "Request failed.";
      try {
        const data = await response.json();
        message = data.error || message;
      } catch (_error) {
        // Keep generic message.
      }
      throw new Error(message);
    }
    return response.json();
  }

  function regionById(regionId) {
    return state.regions.find((region) => region.id === regionId) || null;
  }

  function populateRegionSelect() {
    if (!regionSelect) return;
    const selected = state.currentRegionId || regionSelect.value;
    regionSelect.replaceChildren();
    state.regions.forEach((region) => {
      const option = document.createElement("option");
      option.value = region.id;
      option.textContent =
        region.name + (state.cache[region.id] ? " (downloaded)" : "");
      regionSelect.appendChild(option);
    });
    if (selected && state.regions.some((region) => region.id === selected)) {
      regionSelect.value = selected;
    }
  }

  function renderDownloadedRegions() {
    if (!downloadedEl) return;
    downloadedEl.replaceChildren();
    const ids = Object.keys(state.cache);
    if (!ids.length) {
      const hint = document.createElement("p");
      hint.className = "omap-hint";
      hint.textContent = "No regions downloaded yet.";
      downloadedEl.appendChild(hint);
      return;
    }
    ids.forEach((regionId) => {
      const entry = state.cache[regionId];
      const name =
        (entry.bundle && entry.bundle.region && entry.bundle.region.name) ||
        (regionById(regionId) && regionById(regionId).name) ||
        regionId;
      const row = document.createElement("div");
      row.className = "omap-cached-item";
      const label = document.createElement("span");
      const count = (entry.bundle && entry.bundle.facility_count) || 0;
      label.textContent = `${name} · ${count} facilities · ${formatTime(
        entry.downloadedAt
      )}`;
      const viewBtn = document.createElement("button");
      viewBtn.type = "button";
      viewBtn.className = "btn btn-outline";
      viewBtn.textContent = "View";
      viewBtn.addEventListener("click", () => {
        if (regionSelect) regionSelect.value = regionId;
        showRegion(regionId, true);
      });
      row.append(label, viewBtn);
      downloadedEl.appendChild(row);
    });
  }

  async function showRegion(regionId, preferCache) {
    if (!regionId) return;
    state.currentRegionId = regionId;
    const cached = state.cache[regionId];

    if (cached && (preferCache || !navigator.onLine)) {
      renderBundle(cached.bundle, true);
      setStatus(
        `Showing cached map data for ${
          cached.bundle.region.name
        }. Downloaded ${formatTime(cached.downloadedAt)}.`
      );
    }

    if (!navigator.onLine) {
      if (!cached) {
        state.facilities = [];
        drawFacilities([]);
        renderFacilityList();
        setStatus("You are offline and this region is not downloaded.");
      }
      return;
    }

    try {
      const bundle = await fetchJson(
        `${bundleUrl}?region=${encodeURIComponent(regionId)}`
      );
      renderBundle(bundle, false);
      setStatus(
        cached
          ? `Showing live data for ${bundle.region.name}. Cached copy is available offline.`
          : `Showing live data for ${bundle.region.name}. Download it for offline use.`
      );
    } catch (error) {
      if (cached) {
        renderBundle(cached.bundle, true);
        setStatus("Could not reach the server. Showing cached data.");
      } else {
        setStatus(error.message || "Could not load this region.");
      }
    }
  }

  async function loadRegions() {
    try {
      const data = await fetchJson(regionsUrl);
      state.regions = Array.isArray(data.regions) ? data.regions : [];
    } catch (_error) {
      state.regions = [];
    }

    // Add cached region details when the server is not reachable.
    Object.keys(state.cache).forEach((regionId) => {
      if (!state.regions.some((region) => region.id === regionId)) {
        const region = state.cache[regionId].bundle && state.cache[regionId].bundle.region;
        if (region) state.regions.push(region);
      }
    });

    if (!state.regions.length) {
      setStatus("No map regions are available. Please try again later.");
      return;
    }

    const firstCached = Object.keys(state.cache)[0];
    state.currentRegionId =
      (firstCached && state.regions.some((r) => r.id === firstCached) && firstCached) ||
      state.regions[0].id;

    populateRegionSelect();
    renderDownloadedRegions();
    await showRegion(state.currentRegionId, Boolean(state.cache[state.currentRegionId]));
  }

  function lonToTileX(lng, zoom) {
    return Math.floor(((lng + 180) / 360) * Math.pow(2, zoom));
  }

  function latToTileY(lat, zoom) {
    const rad = (lat * Math.PI) / 180;
    return Math.floor(
      ((1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2) *
        Math.pow(2, zoom)
    );
  }

  function tileUrlsForRegion(region) {
    const urls = [];
    const bounds = region.bounds;
    for (let zoom = region.min_zoom; zoom <= region.max_zoom; zoom += 1) {
      const x1 = lonToTileX(bounds.west, zoom);
      const x2 = lonToTileX(bounds.east, zoom);
      const y1 = latToTileY(bounds.north, zoom);
      const y2 = latToTileY(bounds.south, zoom);
      for (let x = x1; x <= x2; x += 1) {
        for (let y = y1; y <= y2; y += 1) {
          urls.push(`${TILE_HOST}/${zoom}/${x}/${y}.png`);
        }
      }
    }
    return urls;
  }

  function shellUrls() {
    const urls = new Set([pageUrl, window.location.origin + pageUrl]);
    document
      .querySelectorAll("link[rel='stylesheet'], script[src]")
      .forEach((el) => {
        const url = el.href || el.src;
        if (url && /^https?:/.test(url)) urls.add(url);
      });
    urls.add(LEAFLET_CSS);
    urls.add(LEAFLET_JS);
    return Array.from(urls);
  }

  async function ensureServiceWorker() {
    if (!("serviceWorker" in navigator)) return null;
    if (registration) return registration;
    registration = await navigator.serviceWorker.register(swUrl, {
      scope: "/",
    });
    await navigator.serviceWorker.ready;
    return registration;
  }

  function cacheUrlsViaWorker(urls) {
    return new Promise((resolve) => {
      const worker =
        navigator.serviceWorker.controller ||
        (registration && (registration.active || registration.waiting));
      if (!worker) {
        resolve({ cached: 0, failed: urls.length });
        return;
      }
      const channel = new MessageChannel();
      const timer = window.setTimeout(
        () => resolve({ cached: 0, failed: urls.length }),
        180000
      );
      channel.port1.onmessage = (event) => {
        window.clearTimeout(timer);
        resolve(event.data || { cached: 0, failed: urls.length });
      };
      worker.postMessage({ type: "CACHE_URLS", urls }, [channel.port2]);
    });
  }

  async function downloadRegion() {
    const regionId = regionSelect ? regionSelect.value : "";
    if (!regionId) return;
    if (!navigator.onLine) {
      setStatus("You are offline. Connect to the internet to download a region.");
      return;
    }

    const region = regionById(regionId);
    downloadBtn.disabled = true;
    setStatus(`Downloading map and cached facilities for ${region ? region.name : regionId}…`);

    try {
      const bundle = await fetchJson(
        `${bundleUrl}?region=${encodeURIComponent(regionId)}`
      );

      let tileCount = 0;
      if ("serviceWorker" in navigator) {
        try {
          const reg = await ensureServiceWorker();
          if (!reg) throw new Error("Service worker unavailable");
          const urls = shellUrls();
          const tiles = tileUrlsForRegion(bundle.region);
          setStatus(
            `Saving map tiles and facility details for ${bundle.region.name} (${tiles.length} map tiles)…`
          );
          const result = await cacheUrlsViaWorker(urls.concat(tiles));
          tileCount = result.cached || 0;
        } catch (_error) {
          tileCount = 0;
        }
      }

      state.cache[regionId] = {
        bundle,
        downloadedAt: new Date().toISOString(),
        tileCount,
      };
      saveCache();
      populateRegionSelect();
      renderDownloadedRegions();
      renderBundle(bundle, true);

      if (tileCount > 0) {
        setStatus(
          `Downloaded ${bundle.region.name}: ${bundle.facility_count} cached facilities and map tiles. It works offline now.`
        );
      } else {
        setStatus(
          `Saved ${bundle.facility_count} cached facilities for ${bundle.region.name}. Map tiles were not saved in this browser (needs HTTPS or localhost).`
        );
      }
    } catch (error) {
      setStatus(error.message || "Could not download this region. Try again.");
    } finally {
      downloadBtn.disabled = false;
    }
  }

  async function syncCachedRegions() {
    const ids = Object.keys(state.cache);
    if (!ids.length || !navigator.onLine) return;
    setStatus("Back online. Syncing cached facility data…");
    let synced = 0;
    for (const regionId of ids) {
      try {
        const bundle = await fetchJson(
          `${bundleUrl}?region=${encodeURIComponent(regionId)}`
        );
        state.cache[regionId] = {
          ...state.cache[regionId],
          bundle,
          downloadedAt: new Date().toISOString(),
        };
        synced += 1;
        if (state.currentRegionId === regionId) {
          renderBundle(bundle, false);
        }
      } catch (_error) {
        // Keep the old cached copy for this region.
      }
    }
    if (synced > 0) saveCache();
    renderDownloadedRegions();
    renderRegionOptions();
    if (synced > 0) {
      setStatus(
        `Back online. Cached facility data synced at ${new Date().toLocaleTimeString()}.`
      );
    }
  }

  function renderRegionOptions() {
    populateRegionSelect();
  }

  function locateUser() {
    if (!navigator.geolocation) {
      setGuidance("This browser does not support location access.");
      return;
    }
    locateBtn.disabled = true;
    setGuidance("Getting your location…");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        state.userPosition = {
          lat: position.coords.latitude,
          lng: position.coords.longitude,
        };
        locateBtn.disabled = false;
        if (map && typeof L !== "undefined") {
          if (userMarker) userMarker.remove();
          userMarker = L.marker(
            [state.userPosition.lat, state.userPosition.lng],
            {
              icon: L.divIcon({
                className: "",
                html: '<div class="omap-marker you"></div>',
                iconSize: [16, 16],
                iconAnchor: [8, 8],
              }),
            }
          )
            .bindPopup("Your location")
            .addTo(map);
          map.setView(
            [state.userPosition.lat, state.userPosition.lng],
            Math.max(map.getZoom(), 14)
          );
        }
        renderFacilityList();
        const nearest = sortedFacilities()[0];
        setGuidance(
          nearest
            ? `Your location is ready. Nearest facility: ${nearest.name} (${formatDistance(
                nearest._distance
              )} away). Choose "Navigate here" for simple directions.`
            : "Your location is ready. No cached facilities are loaded."
        );
      },
      (error) => {
        locateBtn.disabled = false;
        const messages = {
          1: "Location permission was denied. Allow location access and try again.",
          2: "Your location is unavailable right now.",
          3: "Getting your location timed out. Please try again.",
        };
        setGuidance(
          messages[error.code] || "Could not get your location. Try again."
        );
      },
      { enableHighAccuracy: false, maximumAge: 60000, timeout: 10000 }
    );
  }

  // Wire events.
  regionSelect?.addEventListener("change", () => {
    showRegion(regionSelect.value, Boolean(state.cache[regionSelect.value]));
  });
  downloadBtn?.addEventListener("click", downloadRegion);
  locateBtn?.addEventListener("click", locateUser);

  window.addEventListener("offline", () => {
    updateBadge();
    setStatus("You are offline. Showing cached maps and facilities.");
    if (state.cache[state.currentRegionId]) {
      renderBundle(state.cache[state.currentRegionId].bundle, true);
    } else {
      const cachedId = Object.keys(state.cache)[0];
      if (cachedId) {
        if (regionSelect) regionSelect.value = cachedId;
        renderBundle(state.cache[cachedId].bundle, true);
      }
    }
  });

  window.addEventListener("online", () => {
    updateBadge();
    syncCachedRegions();
  });

  // Start.
  updateBadge();
  initMap();
  if ("serviceWorker" in navigator) {
    ensureServiceWorker().catch(() => {});
  }
  loadRegions();
});
