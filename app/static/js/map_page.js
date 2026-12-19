// Unified Map page: Google Maps live incidents, blocked roads, safe routes, and nearby services.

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
  let infoWindow = null;
  let incidentMarkers = [];
  let incidentMarkerByRef = {};
  let routeLines = [];
  let blockedLines = [];
  let blockedMarkers = [];
  let startEndMarkers = [];
  let nearbyMarkers = [];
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

  function initMap() {
    if (!mapEl || typeof google === "undefined" || !google.maps) {
      if (mapEl && !mapEl.querySelector(".map-offline-fallback")) {
        mapEl.innerHTML =
          '<div class="map-offline-fallback">Google Maps is not available. Add GOOGLE_MAPS_API_KEY to your .env file and reload. Incident, route, and nearby-service lists still work below.</div>';
      }
      return;
    }

    map = new google.maps.Map(mapEl, {
      center: { lat: 27.7172, lng: 85.324 },
      zoom: 12,
      mapTypeControl: false,
      streetViewControl: false,
      fullscreenControl: true,
    });
    infoWindow = new google.maps.InfoWindow();

    renderNavigationOverlays();
    fitMapBounds();
  }

  function getNavigationData() {
    return pageData.navigation || {};
  }

  function renderNavigationOverlays() {
    if (!map || !google.maps) return;
    const nav = getNavigationData();
    const nodes = nav.nodes || [];
    const segments = nav.segments || [];
    const nodeById = {};
    nodes.forEach((node) => {
      nodeById[node.node_id] = node;
    });

    // Blocked road segments as dashed red lines with a warning marker.
    blockedLines.forEach((line) => line.setMap(null));
    blockedMarkers.forEach((marker) => marker.setMap(null));
    blockedLines = [];
    blockedMarkers = [];

    segments.forEach((seg) => {
      if (!seg.is_blocked) return;
      const from = nodeById[seg.from_node];
      const to = nodeById[seg.to_node];
      if (!from || !to) return;

      const path = [
        { lat: from.lat, lng: from.lng },
        { lat: to.lat, lng: to.lng },
      ];
      const line = new google.maps.Polyline({
        path,
        geodesic: true,
        strokeColor: "#e04832",
        strokeOpacity: 0.25,
        strokeWeight: 12,
        map,
      });
      blockedLines.push(line);

      const dashed = new google.maps.Polyline({
        path,
        geodesic: true,
        strokeOpacity: 0,
        map,
        icons: [
          {
            icon: {
              path: "M 0,-1 0,1",
              strokeOpacity: 1,
              strokeColor: "#e04832",
              strokeWeight: 4,
              scale: 4,
            },
            offset: "0",
            repeat: "16px",
          },
        ],
      });
      blockedLines.push(dashed);

      const midpoint = {
        lat: (from.lat + to.lat) / 2,
        lng: (from.lng + to.lng) / 2,
      };
      const marker = new google.maps.Marker({
        position: midpoint,
        map,
        icon: svgMarkerIcon("#e04832", "!", 30),
        title: `Blocked: ${seg.road_name}`,
      });
      marker.addListener("click", () => {
        if (!infoWindow) return;
        infoWindow.setContent(
          `<div class="live-popup"><strong>Blocked road</strong><div>${escapeHtml(
            seg.road_name
          )}</div><div>${escapeHtml(seg.hazard_reason || "Blocked")}</div></div>`
        );
        infoWindow.open(map, marker);
      });
      blockedMarkers.push(marker);
    });

    // Safe route polyline.
    routeLines.forEach((line) => line.setMap(null));
    routeLines = [];
    const route = nav.route || {};
    if (route.found && Array.isArray(route.path) && route.path.length > 1) {
      const path = route.path.map(([lat, lng]) => ({ lat, lng }));
      const halo = new google.maps.Polyline({
        path,
        geodesic: true,
        strokeColor: "#9be3b7",
        strokeOpacity: 0.6,
        strokeWeight: 12,
        map,
      });
      const main = new google.maps.Polyline({
        path,
        geodesic: true,
        strokeColor: "#1d9a5b",
        strokeOpacity: 1,
        strokeWeight: 5,
        map,
      });
      routeLines.push(halo, main);
    }

    // Start and destination pins.
    startEndMarkers.forEach((marker) => marker.setMap(null));
    startEndMarkers = [];
    if (nav.start_node) {
      const startMarker = new google.maps.Marker({
        position: { lat: nav.start_node.lat, lng: nav.start_node.lng },
        map,
        icon: svgMarkerIcon("#1d9a5b", "A", 34),
        title: `Start: ${nav.start_node.name}`,
      });
      startMarker.addListener("click", () => {
        if (!infoWindow) return;
        infoWindow.setContent(
          `<div class="live-popup"><strong>Start</strong><div>${escapeHtml(
            nav.start_node.name
          )}</div><div>${escapeHtml(nav.start_node.area)}</div></div>`
        );
        infoWindow.open(map, startMarker);
      });
      startEndMarkers.push(startMarker);
    }
    if (nav.end_node) {
      const endMarker = new google.maps.Marker({
        position: { lat: nav.end_node.lat, lng: nav.end_node.lng },
        map,
        icon: svgMarkerIcon("#2563eb", "B", 34),
        title: `Destination: ${nav.end_node.name}`,
      });
      endMarker.addListener("click", () => {
        if (!infoWindow) return;
        infoWindow.setContent(
          `<div class="live-popup"><strong>Destination</strong><div>${escapeHtml(
            nav.end_node.name
          )}</div><div>${escapeHtml(nav.end_node.area)}</div></div>`
        );
        infoWindow.open(map, endMarker);
      });
      startEndMarkers.push(endMarker);
    }
  }

  function fitMapBounds() {
    if (!map || !google.maps) return;
    const bounds = new google.maps.LatLngBounds();
    let hasPoints = false;

    const addLatLng = (lat, lng) => {
      if (typeof lat !== "number" || typeof lng !== "number") return;
      bounds.extend({ lat, lng });
      hasPoints = true;
    };

    incidentMarkers.forEach((marker) => {
      const pos = marker.getPosition();
      if (pos) addLatLng(pos.lat(), pos.lng());
    });

    const nav = getNavigationData();
    const route = nav.route || {};
    if (route.found && Array.isArray(route.path)) {
      route.path.forEach(([lat, lng]) => addLatLng(lat, lng));
    }
    if (nav.start_node) addLatLng(nav.start_node.lat, nav.start_node.lng);
    if (nav.end_node) addLatLng(nav.end_node.lat, nav.end_node.lng);
    (nav.segments || []).forEach((seg) => {
      if (!seg.is_blocked) return;
      addLatLng(seg.lat1, seg.lng1);
      addLatLng(seg.lat2, seg.lng2);
    });

    if (hasPoints) {
      map.fitBounds(bounds, { padding: 36, maxZoom: 14 });
      hasInitialFit = true;
    }
  }

  function buildMarkerIcon(incident) {
    const sevSlug = String(incident.severity || "medium").toLowerCase();
    const color = severityColors[sevSlug] || severityColors.medium;
    const code = TYPE_CODES[incident.emergency_type] || "IN";
    return svgMarkerIcon(color, code, 36);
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
      map.setView
        ? map.setView(marker.getPosition(), Math.max(map.getZoom(), 14))
        : map.panTo(marker.getPosition());
      map.setZoom(Math.max(map.getZoom(), 14));
      if (infoWindow) {
        infoWindow.setContent(buildPopupHtml(incident));
        infoWindow.open(map, marker);
      }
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

    if (map && google.maps) {
      incidentMarkers.forEach((marker) => marker.setMap(null));
      incidentMarkers = [];

      incidents.forEach((incident) => {
        if (incident.latitude === null || incident.longitude === null) return;
        const marker = new google.maps.Marker({
          position: { lat: Number(incident.latitude), lng: Number(incident.longitude) },
          map,
          icon: buildMarkerIcon(incident),
          title: incident.reference_id,
        });
        marker.addListener("click", () => {
          selectIncident(incident, false);
          if (infoWindow) {
            infoWindow.setContent(buildPopupHtml(incident));
            infoWindow.open(map, marker);
          }
        });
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
      if (!map || !google.maps) return;
      nearbyMarkers.forEach((marker) => marker.setMap(null));
      nearbyMarkers = [];

      const bounds = new google.maps.LatLngBounds();
      const originPos = { lat: origin.lat, lng: origin.lng };
      bounds.extend(originPos);

      const originMarker = new google.maps.Marker({
        position: originPos,
        map,
        icon: svgMarkerIcon("#2c6bed", "You", 34),
        title: "Your location",
      });
      nearbyMarkers.push(originMarker);

      const colors = {
        hospital: "#e4572e",
        shelter: "#2e8555",
        police: "#2c6bed",
        fire_station: "#d4941a",
      };
      const labels = {
        hospital: "H",
        shelter: "S",
        police: "P",
        fire_station: "F",
      };

      Object.keys(services || {}).forEach((category) => {
        const service = services[category];
        if (!service) return;
        const position = { lat: service.lat, lng: service.lng };
        bounds.extend(position);
        const marker = new google.maps.Marker({
          position,
          map,
          icon: svgMarkerIcon(colors[category] || "#2c6bed", labels[category] || "S", 34),
          title: service.name,
        });
        marker.addListener("click", () => {
          if (!infoWindow) return;
          const distance =
            service.distance_meters < 1000
              ? `${Math.round(service.distance_meters)} m away`
              : `${(service.distance_meters / 1000).toFixed(1)} km away`;
          infoWindow.setContent(
            `<div class="live-popup"><strong>${escapeHtml(service.name)}</strong><div>${escapeHtml(
              category.replace("_", " ")
            )}</div><div>${escapeHtml(distance)}</div>${
              service.address ? `<div>${escapeHtml(service.address)}</div>` : ""
            }</div>`
          );
          infoWindow.open(map, marker);
        });
        nearbyMarkers.push(marker);
      });

      map.fitBounds(bounds, { padding: 40, maxZoom: 15 });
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
