// Unified Map page: OpenStreetMap (Leaflet) live incidents, blocked roads, safe routes, and nearby services.

document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("map-page-root");
  if (!root) return;

  const dataEl = document.getElementById("map-page-data");
  let pageData = {};
  if (dataEl) {
    try {
      pageData = JSON.parse(dataEl.textContent);
    } catch (_err) {
      pageData = {};
    }
  }

  const feedUrl = root.getAttribute("data-feed-url");
  const mapEl = document.getElementById("unified-map");
  const emptyBanner = document.getElementById("live-map-empty-banner");
  const countEl = document.getElementById("live-map-count");
  const updatedEl = document.getElementById("live-map-updated");
  const listEl = document.getElementById("live-map-incident-list");

  const filterForm = document.getElementById("live-map-filter-form");
  const typeSelect = document.getElementById("map-filter-type");
  const statusSelect = document.getElementById("map-filter-status");
  const regionInput = document.getElementById("map-filter-region");
  const resetBtn = document.getElementById("live-map-reset-btn");
  const autoToggleBtn = document.getElementById("live-map-auto-toggle");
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

  const severityColors = {
    critical: "#dc2626",
    high: "#ea580c",
    medium: "#d97706",
    low: "#16a34a",
  };

  let map = null;
  let blockedLayer = null;
  let routeLayer = null;
  let startEndLayer = null;
  let incidentLayer = null;
  let nearbyLayer = null;
  let incidentMarkers = [];
  let incidentMarkerByRef = {};
  let autoRefreshTimer = null;
  let autoEnabled = true;
  let selectedRef = null;
  let hasInitialFit = false;

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function svgMarkerIcon(fill, label, size = 38) {
    const radius = 17;
    const center = size / 2;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}">
      <circle cx="${center}" cy="${center}" r="${radius}" fill="${fill}" stroke="#ffffff" stroke-width="2.5"/>
      <text x="${center}" y="${center + 4}" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" font-weight="700" fill="#ffffff">${escapeHtml(label)}</text>
    </svg>`;
    return "data:image/svg+xml;charset=UTF-8," + encodeURIComponent(svg);
  }

  function leafletMarkerIcon(fill, label, size = 38) {
    return L.icon({
      iconUrl: svgMarkerIcon(fill, label, size),
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
      popupAnchor: [0, -size / 2],
    });
  }

  function initMap() {
    if (!mapEl || typeof L === "undefined") {
      if (mapEl && !mapEl.querySelector(".map-offline-fallback")) {
        mapEl.innerHTML =
          '<div class="map-offline-fallback">OpenStreetMap library is not available. Check your internet connection and reload. Incident, route, and nearby-service lists still work below.</div>';
      }
      return;
    }

    map = L.map(mapEl, { zoomControl: true }).setView([27.7172, 85.324], 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 19,
      crossOrigin: true,
    }).addTo(map);
    blockedLayer = L.layerGroup().addTo(map);
    routeLayer = L.layerGroup().addTo(map);
    startEndLayer = L.layerGroup().addTo(map);
    incidentLayer = L.layerGroup().addTo(map);
    nearbyLayer = L.layerGroup().addTo(map);

    renderNavigationOverlays();
    fitMapBounds();
  }

  function getNavigationData() {
    return pageData.navigation || {};
  }

  function renderNavigationOverlays() {
    if (!map || !blockedLayer) return;
    const nav = getNavigationData();
    const nodes = nav.nodes || [];
    const segments = nav.segments || [];
    const nodeById = {};
    nodes.forEach((node) => {
      nodeById[node.node_id] = node;
    });

    // Blocked road segments as dashed red lines with a warning marker.
    blockedLayer.clearLayers();

    segments.forEach((seg) => {
      if (!seg.is_blocked) return;
      const from = nodeById[seg.from_node];
      const to = nodeById[seg.to_node];
      if (!from || !to) return;

      const path = [
        [from.lat, from.lng],
        [to.lat, to.lng],
      ];
      L.polyline(path, { color: "#e04832", opacity: 0.25, weight: 12 }).addTo(
        blockedLayer
      );
      L.polyline(path, {
        color: "#e04832",
        opacity: 1,
        weight: 4,
        dashArray: "8 8",
      }).addTo(blockedLayer);

      const midpoint = [
        (from.lat + to.lat) / 2,
        (from.lng + to.lng) / 2,
      ];
      L.marker(midpoint, {
        icon: leafletMarkerIcon("#e04832", "!", 30),
        title: `Blocked: ${seg.road_name}`,
      })
        .bindPopup(
          `<div class="live-popup"><strong>Blocked road</strong><div>${escapeHtml(
            seg.road_name
          )}</div><div>${escapeHtml(seg.hazard_reason || "Blocked")}</div></div>`
        )
        .addTo(blockedLayer);
    });

    // Safe route polyline.
    routeLayer.clearLayers();
    const route = nav.route || {};
    if (route.found && Array.isArray(route.path) && route.path.length > 1) {
      const path = route.path.map(([lat, lng]) => [lat, lng]);
      L.polyline(path, { color: "#9be3b7", opacity: 0.6, weight: 12 }).addTo(
        routeLayer
      );
      L.polyline(path, { color: "#1d9a5b", opacity: 1, weight: 5 }).addTo(
        routeLayer
      );
    }

    // Start and destination pins.
    startEndLayer.clearLayers();
    if (nav.start_node) {
      L.marker([nav.start_node.lat, nav.start_node.lng], {
        icon: leafletMarkerIcon("#1d9a5b", "A", 34),
        title: `Start: ${nav.start_node.name}`,
      })
        .bindPopup(
          `<div class="live-popup"><strong>Start</strong><div>${escapeHtml(
            nav.start_node.name
          )}</div><div>${escapeHtml(nav.start_node.area)}</div></div>`
        )
        .addTo(startEndLayer);
    }
    if (nav.end_node) {
      L.marker([nav.end_node.lat, nav.end_node.lng], {
        icon: leafletMarkerIcon("#2563eb", "B", 34),
        title: `Destination: ${nav.end_node.name}`,
      })
        .bindPopup(
          `<div class="live-popup"><strong>Destination</strong><div>${escapeHtml(
            nav.end_node.name
          )}</div><div>${escapeHtml(nav.end_node.area)}</div></div>`
        )
        .addTo(startEndLayer);
    }
  }

  function fitMapBounds() {
    if (!map) return;
    const points = [];

    const addPoint = (lat, lng) => {
      if (typeof lat !== "number" || typeof lng !== "number") return;
      points.push([lat, lng]);
    };

    incidentMarkers.forEach((marker) => {
      const pos = marker.getLatLng();
      if (pos) addPoint(pos.lat, pos.lng);
    });

    const nav = getNavigationData();
    const route = nav.route || {};
    if (route.found && Array.isArray(route.path)) {
      route.path.forEach(([lat, lng]) => addPoint(lat, lng));
    }
    if (nav.start_node) addPoint(nav.start_node.lat, nav.start_node.lng);
    if (nav.end_node) addPoint(nav.end_node.lat, nav.end_node.lng);
    (nav.segments || []).forEach((seg) => {
      if (!seg.is_blocked) return;
      addPoint(seg.lat1, seg.lng1);
      addPoint(seg.lat2, seg.lng2);
    });

    if (points.length > 0) {
      map.fitBounds(points, { padding: [36, 36], maxZoom: 14 });
      hasInitialFit = true;
    }
  }

  function buildMarkerIcon(incident) {
    const sevSlug = String(incident.severity || "medium").toLowerCase();
    const color = severityColors[sevSlug] || severityColors.medium;
    const code = TYPE_CODES[incident.emergency_type] || "IN";
    return leafletMarkerIcon(color, code, 36);
  }

  function buildPopupHtml(incident) {
    const sevSlug = String(incident.severity || "medium").toLowerCase();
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
    const sevSlug = String(incident.severity || "medium").toLowerCase();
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

    const marker = incidentMarkerByRef[incident.reference_id];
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
      const sevSlug = String(incident.severity || "medium").toLowerCase();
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
    incidentMarkerByRef = {};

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

    if (map && incidentLayer) {
      incidentLayer.clearLayers();
      incidentMarkers = [];

      incidents.forEach((incident) => {
        if (incident.latitude === null || incident.longitude === null) return;
        const marker = L.marker(
          [Number(incident.latitude), Number(incident.longitude)],
          {
            icon: buildMarkerIcon(incident),
            title: incident.reference_id,
          }
        );
        marker.bindPopup(buildPopupHtml(incident));
        marker.on("click", () => selectIncident(incident, false));
        marker.addTo(incidentLayer);
        incidentMarkers.push(marker);
        incidentMarkerByRef[incident.reference_id] = marker;
      });

      if (fitBounds || !hasInitialFit) {
        fitMapBounds();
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
      // Keep the last rendered markers when a transient poll fails.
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

  // --- Nearby services markers hook (called from nearby.js) ---
  window.ResponZaMap = {
    showNearbyServices(origin, services) {
      if (!map || !nearbyLayer) return;
      nearbyLayer.clearLayers();

      const bounds = [[origin.lat, origin.lng]];

      L.marker([origin.lat, origin.lng], {
        icon: leafletMarkerIcon("#2c6bed", "You", 34),
        title: "Your location",
      }).addTo(nearbyLayer);

      const colors = {
        hospital: "#e4572e",
        clinic: "#7c3aed",
        shelter: "#2e8555",
        police: "#2c6bed",
        fire_station: "#d4941a",
      };
      const labels = {
        hospital: "H",
        clinic: "C",
        shelter: "S",
        police: "P",
        fire_station: "F",
      };

      Object.keys(services || {}).forEach((category) => {
        const service = services[category];
        if (!service) return;
        bounds.push([service.lat, service.lng]);
        const distance =
          service.distance_meters < 1000
            ? `${Math.round(service.distance_meters)} m away`
            : `${(service.distance_meters / 1000).toFixed(1)} km away`;
        L.marker([service.lat, service.lng], {
          icon: leafletMarkerIcon(colors[category] || "#2c6bed", labels[category] || "S", 34),
          title: service.name,
        })
          .bindPopup(
            `<div class="live-popup"><strong>${escapeHtml(service.name)}</strong><div>${escapeHtml(
              category.replace("_", " ")
            )}</div><div>${escapeHtml(distance)}</div>${
              service.address ? `<div>${escapeHtml(service.address)}</div>` : ""
            }</div>`
          )
          .addTo(nearbyLayer);
      });

      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 });
    },
  };

  // Initial render from server-embedded payload
  initMap();
  renderMapData(pageData.live || {}, true);
  if (map) fitMapBounds();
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

  autoToggleBtn?.addEventListener("click", () => {
    autoEnabled = !autoEnabled;
    autoToggleBtn.setAttribute("data-enabled", autoEnabled ? "1" : "0");
    autoToggleBtn.textContent = autoEnabled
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
