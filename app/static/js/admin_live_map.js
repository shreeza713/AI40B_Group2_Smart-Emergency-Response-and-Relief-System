// Interactive Leaflet + OpenStreetMap Live Incident Monitoring for RespONZa Admin.

document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("admin-live-map-root");
  if (!root) return;

  const feedUrl = root.getAttribute("data-feed-url");
  const mapEl = document.getElementById("live-incidents-map");
  const emptyBanner = document.getElementById("live-map-empty-banner");
  const countEl = document.getElementById("live-map-count");
  const updatedEl = document.getElementById("live-map-updated");
  const listEl = document.getElementById("live-map-incident-list");

  const filterForm = document.getElementById("live-map-filter-form");
  const typeSelect = document.getElementById("map-filter-type");
  const statusSelect = document.getElementById("map-filter-status");
  const regionInput = document.getElementById("map-filter-region");
  const resetBtn = document.getElementById("live-map-reset-btn");
  const refreshBtn = document.getElementById("live-map-auto-toggle");
  const refreshNowBtn = document.getElementById("live-map-refresh-btn");

  const placeholderEl = document.getElementById("inspector-placeholder");
  const detailsEl = document.getElementById("inspector-details");
  const badgeEl = document.getElementById("inspector-badge");

  const TYPE_CODES = {
    Fire: "FR",
    "Medical Emergency": "MD",
    "Road Accident": "RA",
    Flood: "FL",
    Landslide: "LS",
    Earthquake: "EQ",
    "Building Collapse": "BC",
    "Rescue Required": "RS",
    Other: "OT",
  };

  let map = null;
  let markerLayer = null;
  let markerByRef = {};
  let autoRefreshTimer = null;
  let autoEnabled = true;
  let hasFittedInitialBounds = false;
  let selectedRef = null;

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function initLeafletMap() {
    if (!mapEl || typeof L === "undefined") {
      if (mapEl) {
        mapEl.innerHTML =
          '<div class="live-map-offline-fallback">Map library unavailable offline. Use the incident list on the right to inspect live MySQL records.</div>';
      }
      return;
    }

    map = L.map(mapEl, { zoomControl: true }).setView([27.7172, 85.324], 7);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);
    markerLayer = L.layerGroup().addTo(map);
  }

  function buildMarkerIcon(incident) {
    const sevSlug = (incident.severity || "medium").toLowerCase();
    const code = TYPE_CODES[incident.emergency_type] || "IN";
    return L.divIcon({
      className: "live-marker-wrapper",
      html: `<div class="live-marker live-marker--${escapeHtml(sevSlug)}" title="${escapeHtml(
        incident.reference_id
      )}">${escapeHtml(code)}</div>`,
      iconSize: [34, 34],
      iconAnchor: [17, 17],
      popupAnchor: [0, -16],
    });
  }

  function buildPopupHtml(incident) {
    const sevSlug = (incident.severity || "medium").toLowerCase();
    const assigned = incident.assigned_resources
      ? escapeHtml(incident.assigned_resources)
      : "No resources assigned yet";

    return `
      <div class="live-popup">
        <div class="live-popup__top">
          <strong>${escapeHtml(incident.reference_id)}</strong>
          <span class="severity-pill severity-pill--${escapeHtml(sevSlug)}">${escapeHtml(
      incident.severity
    )}</span>
        </div>
        <div><strong>Type:</strong> ${escapeHtml(incident.emergency_type)}</div>
        <div><strong>Status:</strong> ${escapeHtml(incident.status)}</div>
        <div><strong>Location:</strong> ${escapeHtml(incident.location)}</div>
        <div><strong>Submitted:</strong> ${escapeHtml(incident.submitted_at)}</div>
        <div><strong>Assigned:</strong> ${assigned}</div>
        <div class="live-popup__desc">${escapeHtml(incident.description)}</div>
      </div>
    `;
  }

  function selectIncident(incident, panToMarker = false) {
    selectedRef = incident.reference_id;
    if (placeholderEl) placeholderEl.style.display = "none";
    if (detailsEl) detailsEl.style.display = "flex";
    if (badgeEl) badgeEl.textContent = incident.reference_id;

    document.getElementById("ins-ref").textContent = incident.reference_id;
    document.getElementById("ins-type").textContent = incident.emergency_type;

    const sevEl = document.getElementById("ins-severity");
    const sevSlug = (incident.severity || "medium").toLowerCase();
    sevEl.innerHTML = `<span class="severity-pill severity-pill--${escapeHtml(
      sevSlug
    )}">${escapeHtml(incident.severity)}</span>`;

    document.getElementById("ins-status").textContent = incident.status;
    document.getElementById("ins-location").textContent = incident.location;
    document.getElementById("ins-coords").textContent =
      incident.latitude !== null && incident.longitude !== null
        ? `${Number(incident.latitude).toFixed(6)}, ${Number(incident.longitude).toFixed(6)}`
        : "Not provided";
    document.getElementById("ins-submitted").textContent = incident.submitted_at;
    document.getElementById("ins-resources").textContent =
      incident.assigned_resources || "No resources assigned yet";
    document.getElementById("ins-description").textContent = incident.description;

    document.querySelectorAll(".live-queue-item").forEach((el) => {
      el.classList.toggle(
        "is-selected",
        el.getAttribute("data-ref") === incident.reference_id
      );
    });

    const marker = markerByRef[incident.reference_id];
    if (panToMarker && map && marker) {
      map.setView(marker.getLatLng(), Math.max(map.getZoom(), 14), {
        animate: true,
      });
      marker.openPopup();
    }
  }

  function renderQueue(incidents) {
    if (!listEl) return;
    if (!incidents.length) {
      listEl.innerHTML =
        '<div class="live-queue-empty">No GPS-mapped incidents match the current filters.</div>';
      return;
    }

    listEl.innerHTML = "";
    incidents.forEach((incident) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "live-queue-item";
      if (selectedRef === incident.reference_id) {
        btn.classList.add("is-selected");
      }
      btn.setAttribute("data-ref", incident.reference_id);
      const sevSlug = (incident.severity || "medium").toLowerCase();
      btn.innerHTML = `
        <div class="live-queue-item__top">
          <strong>${escapeHtml(incident.reference_id)}</strong>
          <span class="severity-pill severity-pill--${escapeHtml(sevSlug)}">${escapeHtml(
        incident.severity
      )}</span>
        </div>
        <div class="live-queue-item__sub">${escapeHtml(
          incident.emergency_type
        )} · ${escapeHtml(incident.location)}</div>
        <div class="live-queue-item__meta">${escapeHtml(incident.status)} · ${escapeHtml(
        incident.submitted_at
      )}</div>
      `;
      btn.addEventListener("click", () => selectIncident(incident, true));
      listEl.appendChild(btn);
    });
  }

  function renderMapData(payload, fitBounds = false) {
    const incidents = payload.incidents || [];
    markerByRef = {};

    if (countEl) {
      countEl.textContent = `${payload.mapped_count || 0} mapped · ${
        payload.unmapped_count || 0
      } unmapped`;
    }
    if (updatedEl && payload.refreshed_at) {
      updatedEl.textContent = `Updated: ${payload.refreshed_at}`;
    }

    if (emptyBanner) {
      emptyBanner.style.display = incidents.length === 0 ? "block" : "none";
    }

    if (map && markerLayer) {
      markerLayer.clearLayers();
      const bounds = [];

      incidents.forEach((incident) => {
        if (incident.latitude === null || incident.longitude === null) return;
        const latLng = [incident.latitude, incident.longitude];
        bounds.push(latLng);

        const marker = L.marker(latLng, { icon: buildMarkerIcon(incident) });
        marker.bindPopup(buildPopupHtml(incident));
        marker.on("click", () => selectIncident(incident, false));
        marker.addTo(markerLayer);
        markerByRef[incident.reference_id] = marker;
      });

      if (bounds.length > 0 && (fitBounds || !hasFittedInitialBounds)) {
        map.fitBounds(bounds, { padding: [36, 36], maxZoom: 14 });
        hasFittedInitialBounds = true;
      }
    }

    renderQueue(incidents);

    if (selectedRef) {
      const updatedSelected = incidents.find((i) => i.reference_id === selectedRef);
      if (updatedSelected) {
        selectIncident(updatedSelected, false);
      }
    }
  }

  function currentQueryParams() {
    const params = new URLSearchParams();
    params.set("type", typeSelect ? typeSelect.value : "all");
    params.set("status", statusSelect ? statusSelect.value : "active");
    params.set("region", regionInput ? regionInput.value.trim() : "");
    return params;
  }

  async function refreshIncidents(fitBounds = false) {
    if (!feedUrl) return;
    try {
      const params = currentQueryParams();
      const response = await fetch(`${feedUrl}?${params.toString()}`, {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (response.status === 401 || response.status === 403) {
        stopAutoRefresh();
        return;
      }
      if (!response.ok) return;
      const data = await response.json();
      renderMapData(data, fitBounds);
    } catch (_err) {
      // Preserve last rendered markers if a transient poll fails.
    }
  }

  function startAutoRefresh() {
    stopAutoRefresh();
    autoRefreshTimer = setInterval(() => {
      if (autoEnabled) {
        refreshIncidents(false);
      }
    }, 15000);
  }

  function stopAutoRefresh() {
    if (autoRefreshTimer) {
      clearInterval(autoRefreshTimer);
      autoRefreshTimer = null;
    }
  }

  function syncRegionChips() {
    const currentRegion = (regionInput ? regionInput.value : "").trim().toLowerCase();
    document.querySelectorAll(".js-region-chip").forEach((chip) => {
      const chipVal = (chip.getAttribute("data-region") || "").toLowerCase();
      chip.classList.toggle("is-active", chipVal === currentRegion);
    });
  }

  // Initial render from server-embedded MySQL payload
  initLeafletMap();
  const initialEl = document.getElementById("initial-live-map-data");
  if (initialEl) {
    try {
      const initialData = JSON.parse(initialEl.textContent);
      renderMapData(initialData, true);
    } catch (_err) {
      // Ignore parse failure and fetch cleanly
    }
  }
  startAutoRefresh();

  if (filterForm) {
    filterForm.addEventListener("submit", (event) => {
      event.preventDefault();
      syncRegionChips();
      refreshIncidents(true);
    });
  }

  [typeSelect, statusSelect].forEach((sel) => {
    sel?.addEventListener("change", () => refreshIncidents(true));
  });

  document.querySelectorAll(".js-region-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      if (regionInput) {
        regionInput.value = chip.getAttribute("data-region") || "";
      }
      syncRegionChips();
      refreshIncidents(true);
    });
  });

  resetBtn?.addEventListener("click", () => {
    if (typeSelect) typeSelect.value = "all";
    if (statusSelect) statusSelect.value = "active";
    if (regionInput) regionInput.value = "";
    syncRegionChips();
    refreshIncidents(true);
  });

  refreshNowBtn?.addEventListener("click", () => refreshIncidents(false));

  refreshBtn?.addEventListener("click", () => {
    autoEnabled = !autoEnabled;
    refreshBtn.setAttribute("data-enabled", autoEnabled ? "1" : "0");
    refreshBtn.textContent = autoEnabled
      ? "Auto-Refresh: ON (15s)"
      : "Auto-Refresh: PAUSED";
    if (autoEnabled) {
      startAutoRefresh();
      refreshIncidents(false);
    } else {
      stopAutoRefresh();
    }
  });
});
