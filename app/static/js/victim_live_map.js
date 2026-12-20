// Live victim location map for administrators (US 3.1).

document.addEventListener("DOMContentLoaded", () => {
  const mapEl = document.getElementById("victim-map");
  if (!mapEl) return;

  const feedUrl = mapEl.getAttribute("data-feed");
  const countEl = document.getElementById("marker-count");
  const statusEl = document.getElementById("map-status");
  const alertListEl = document.getElementById("alert-list");
  const filterInputs = Array.from(
    document.querySelectorAll("#filters input[type='checkbox']")
  );

  const TYPE_CATEGORY = {
    Fire: "fire",
    "Medical Emergency": "medical",
    "Road Accident": "traffic",
    Flood: "flood",
  };

  let map = null;
  let markerLayer = null;
  let markersByRef = {};
  let refreshTimer = null;
  let hasFitted = false;

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function categoryOf(victim) {
    return TYPE_CATEGORY[victim.emergency_type] || "other";
  }

  function isCritical(victim) {
    return victim.severity === "Critical" || victim.severity === "High";
  }

  function enabledCategories() {
    return new Set(
      filterInputs.filter((input) => input.checked).map((input) => input.value)
    );
  }

  function initMap() {
    if (typeof L === "undefined") {
      mapEl.innerHTML =
        '<div class="vmap-offline">Map library unavailable. Check your internet connection.</div>';
      return;
    }
    map = L.map(mapEl, { zoomControl: true }).setView([27.7172, 85.324], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);
    markerLayer = L.layerGroup().addTo(map);
  }

  function buildIcon(victim) {
    const tone = isCritical(victim) ? "critical" : "moderate";
    return L.divIcon({
      className: "vmap-marker-wrapper",
      html: `<div class="vmap-marker ${tone}" title="${escapeHtml(
        victim.reference_id
      )}"></div>`,
      iconSize: [18, 18],
      iconAnchor: [9, 9],
      popupAnchor: [0, -10],
    });
  }

  function buildPopup(victim) {
    return `
      <div class="vmap-popup">
        <strong>${escapeHtml(victim.reference_id)}</strong>
        <div><strong>Type:</strong> ${escapeHtml(victim.emergency_type)}</div>
        <div><strong>Severity:</strong> ${escapeHtml(victim.severity)}</div>
        <div><strong>Location:</strong> ${escapeHtml(victim.location)}</div>
      </div>
    `;
  }

  function formatAge(ageSeconds) {
    const seconds = Number(ageSeconds);
    if (!Number.isFinite(seconds) || seconds < 0) return "just now";
    if (seconds < 60) return `${Math.floor(seconds)}s ago`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    return `${Math.floor(seconds / 3600)}h ago`;
  }

  function focusOn(ref, openPopup) {
    const marker = markersByRef[ref];
    if (!map || !marker) return;
    map.setView(marker.getLatLng(), Math.max(map.getZoom(), 15), {
      animate: true,
    });
    if (openPopup) marker.openPopup();
  }

  function renderAlerts(victims) {
    if (!alertListEl) return;
    if (!victims.length) {
      alertListEl.innerHTML =
        '<p class="vmap-empty">No active victim locations.</p>';
      return;
    }
    alertListEl.innerHTML = "";
    victims.forEach((victim) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "vmap-alert" + (isCritical(victim) ? " critical" : "");
      btn.innerHTML = `
        <strong>${escapeHtml(victim.reference_id)} · ${escapeHtml(
          victim.emergency_type
        )}</strong>
        <span>${escapeHtml(victim.location)} · ${escapeHtml(
          formatAge(victim.age_seconds)
        )}</span>
      `;
      btn.addEventListener("click", () => focusOn(victim.reference_id, true));
      alertListEl.appendChild(btn);
    });
  }

  function render(victims) {
    const active = enabledCategories();
    const visible = victims.filter((victim) =>
      active.has(categoryOf(victim))
    );

    if (countEl) countEl.textContent = String(visible.length);

    markersByRef = {};
    if (map && markerLayer) {
      markerLayer.clearLayers();
      const bounds = [];
      visible.forEach((victim) => {
        const latLng = [victim.latitude, victim.longitude];
        bounds.push(latLng);
        const marker = L.marker(latLng, { icon: buildIcon(victim) });
        marker.bindPopup(buildPopup(victim));
        marker.addTo(markerLayer);
        markersByRef[victim.reference_id] = marker;
      });

      if (bounds.length && !hasFitted) {
        map.fitBounds(bounds, { padding: [36, 36], maxZoom: 14 });
        hasFitted = true;
      }
    }

    renderAlerts(visible);
  }

  async function refresh() {
    if (!feedUrl) return;
    try {
      const response = await fetch(feedUrl, {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (response.status === 401 || response.status === 403) {
        stopRefresh();
        if (statusEl) statusEl.textContent = "Session expired. Sign in again.";
        return;
      }
      if (!response.ok) throw new Error("Feed error");
      const data = await response.json();
      const victims = data.victims || [];
      render(victims);
      if (statusEl) {
        statusEl.textContent = `Updated ${new Date().toLocaleTimeString()}`;
      }
    } catch (_err) {
      if (statusEl) statusEl.textContent = "Unable to load locations. Retrying…";
    }
  }

  function stopRefresh() {
    if (refreshTimer) {
      clearInterval(refreshTimer);
      refreshTimer = null;
    }
  }

  initMap();
  refresh();
  refreshTimer = setInterval(refresh, 10000);

  filterInputs.forEach((input) => {
    input.addEventListener("change", refresh);
  });
});
