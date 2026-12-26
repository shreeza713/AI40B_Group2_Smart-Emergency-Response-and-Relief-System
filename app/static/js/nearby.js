document.addEventListener("DOMContentLoaded", () => {
  const searchButton = document.getElementById("nearby-search");
  const status = document.getElementById("nearby-status");
  const results = document.getElementById("nearby-results");
  if (!searchButton || !status || !results) {
    return;
  }

  const categories = [
    { key: "hospital", label: "Hospital" },
    { key: "clinic", label: "Clinic" },
    { key: "shelter", label: "Shelter" },
    { key: "police", label: "Police station" },
    { key: "fire_station", label: "Fire station" },
  ];

  const formatDistance = (meters) =>
    meters < 1000 ? `${Math.round(meters)} m away` : `${(meters / 1000).toFixed(1)} km away`;

  const createElement = (tagName, className, text) => {
    const element = document.createElement(tagName);
    element.className = className;
    element.textContent = text;
    return element;
  };

  const renderCategoryCard = (category, options, origin, onSelectionChange, radiusKm) => {
    let selectedIndex = 0;
    let swipeStart = null;
    const card = createElement("article", `nearby-card nearby-card--${category.key}`, "");
    const heading = createElement("h3", "", category.label);

    const showOption = (index) => {
      selectedIndex = (index + options.length) % options.length;
      const option = options[selectedIndex];
      card.replaceChildren(heading);
      card.append(createElement("span", "nearby-card__name", option.name));
      card.append(
        createElement(
          "span",
          "nearby-card__distance",
          formatDistance(option.distance_meters),
        ),
      );
      if (option.address) {
        card.append(createElement("span", "nearby-card__address", option.address));
      }

      const directions = document.createElement("a");
      directions.className = "nearby-card__directions";
      directions.href = `https://www.openstreetmap.org/directions?engine=fossgis_osrm_car&route=${origin.lat},${origin.lng};${option.lat},${option.lng}`;
      directions.target = "_blank";
      directions.rel = "noopener noreferrer";
      directions.textContent = "Get directions";
      card.append(directions);

      if (options.length > 1) {
        const controls = createElement("div", "nearby-card__choices", "");
        const previous = createElement("button", "", "Previous");
        previous.type = "button";
        previous.setAttribute("aria-label", `Previous ${category.label.toLowerCase()} location`);
        previous.addEventListener("click", () => showOption(selectedIndex - 1));

        const count = createElement(
          "span",
          "nearby-card__option-count",
          `${selectedIndex + 1} of ${options.length}`,
        );
        const next = createElement("button", "", "Next");
        next.type = "button";
        next.setAttribute("aria-label", `Next ${category.label.toLowerCase()} location`);
        next.addEventListener("click", () => showOption(selectedIndex + 1));

        controls.append(previous, count, next);
        card.append(controls);
        card.append(
          createElement(
            "span",
            "nearby-card__swipe-hint",
            "Swipe or use Previous / Next",
          ),
        );
      }

      onSelectionChange(option);
    };

    card.append(heading);
    if (!options.length) {
      card.append(
        createElement(
          "span",
          "nearby-card__empty",
          `No ${category.label.toLowerCase()} found within ${radiusKm} km.`,
        ),
      );
      return card;
    }

    card.addEventListener("pointerdown", (event) => {
      if (event.target.closest("a, button")) {
        swipeStart = null;
        return;
      }
      swipeStart = { x: event.clientX, y: event.clientY };
    });
    card.addEventListener("pointerup", (event) => {
      if (!swipeStart || options.length < 2) return;
      const horizontalDelta = event.clientX - swipeStart.x;
      const verticalDelta = event.clientY - swipeStart.y;
      swipeStart = null;
      if (Math.abs(horizontalDelta) < 45 || Math.abs(horizontalDelta) <= Math.abs(verticalDelta)) {
        return;
      }
      showOption(selectedIndex + (horizontalDelta < 0 ? 1 : -1));
    });
    card.addEventListener("pointercancel", () => {
      swipeStart = null;
    });

    showOption(selectedIndex);
    return card;
  };

  const renderResults = (services, origin, searchRadiusMeters, onSelectionChange) => {
    results.replaceChildren();
    const radiusKm = Math.round(searchRadiusMeters / 1000);
    const selectedServices = {};
    let buildingCards = true;

    categories.forEach((category) => {
      const options = services[category.key];
      if (options.length) {
        selectedServices[category.key] = options[0];
      }
      const card = renderCategoryCard(
        category,
        options,
        origin,
        (option) => {
          selectedServices[category.key] = option;
          if (!buildingCards) {
            onSelectionChange(selectedServices);
          }
        },
        radiusKm,
      );
      results.append(card);
    });

    results.hidden = false;
    buildingCards = false;
    onSelectionChange(selectedServices);
    return selectedServices;
  };

  const searchNearbyServices = async (latitude, longitude) => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45000);

    try {
      const response = await fetch(searchButton.dataset.nearbyUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": searchButton.dataset.csrfToken,
        },
        body: JSON.stringify({ lat: latitude, lng: longitude }),
        signal: controller.signal,
      });

      let data;
      try {
        data = await response.json();
      } catch {
        throw new Error("The server returned an invalid nearby-services response.");
      }

      if (!response.ok) {
        throw new Error(data.error || "Nearby services could not be loaded. Please try again.");
      }
      if (
        !data.services ||
        typeof data.services !== "object" ||
        !categories.every((category) => Array.isArray(data.services[category.key])) ||
        !Number.isFinite(data.search_radius_meters) ||
        data.search_radius_meters <= 0
      ) {
        throw new Error("The server returned an invalid nearby-services response.");
      }

      return data;
    } finally {
      window.clearTimeout(timeout);
    }
  };

  const handleLocationError = (error) => {
    const messages = {
      1: "Location permission was denied. Allow location access in your browser and try again.",
      2: "Your location is unavailable right now. Check your device location settings and try again.",
      3: "Getting your location timed out. Please try again.",
    };
    status.textContent = messages[error.code] || "Could not get your location. Please try again.";
  };

  searchButton.addEventListener("click", () => {
    if (!navigator.geolocation) {
      status.textContent = "This browser does not support location access.";
      return;
    }

    searchButton.disabled = true;
    status.textContent = "Getting your location…";
    results.hidden = true;

    navigator.geolocation.getCurrentPosition(async (position) => {
      const origin = {
        lat: position.coords.latitude,
        lng: position.coords.longitude,
      };

      status.textContent = "Searching for the nearest services…";
      try {
        const data = await searchNearbyServices(origin.lat, origin.lng);
        const selectedServices = renderResults(
          data.services,
          origin,
          data.search_radius_meters,
          (selection) => {
            if (window.ResponZaMap && typeof window.ResponZaMap.showNearbyServices === "function") {
              window.ResponZaMap.showNearbyServices(origin, selection);
            }
          },
        );
        if (window.ResponZaMap && typeof window.ResponZaMap.showNearbyServices === "function") {
          window.ResponZaMap.showNearbyServices(origin, selectedServices);
        }
        const radiusKm = Math.round(data.search_radius_meters / 1000);
        status.textContent = `Showing the nearest services within ${radiusKm} km (${data.result_count} map results checked).`;
      } catch (error) {
        status.textContent = error.name === "AbortError"
          ? "The nearby search timed out. Please try again."
          : error.message || "Could not search nearby services. Please try again.";
      } finally {
        searchButton.disabled = false;
      }
    }, (error) => {
      handleLocationError(error);
      searchButton.disabled = false;
    }, {
      enableHighAccuracy: false,
      maximumAge: 60000,
      timeout: 10000,
    });
  });
});
