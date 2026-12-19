document.addEventListener("DOMContentLoaded", () => {
  const searchButton = document.getElementById("nearby-search");
  const status = document.getElementById("nearby-status");
  const results = document.getElementById("nearby-results");
  if (!searchButton || !status || !results) {
    return;
  }

  const categories = [
    { key: "hospital", label: "Hospital" },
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

  const renderResults = (services, origin) => {
    results.replaceChildren();

    categories.forEach((category) => {
      const card = createElement("article", `nearby-card nearby-card--${category.key}`, "");
      card.append(createElement("h3", "", category.label));
      const nearest = services[category.key];

      if (!nearest) {
        card.append(createElement("span", "nearby-card__empty", `No ${category.label.toLowerCase()} found within 10 km.`));
      } else {
        card.append(createElement("span", "nearby-card__name", nearest.name));
        card.append(createElement("span", "nearby-card__distance", formatDistance(nearest.distance_meters)));
        if (nearest.address) {
          card.append(createElement("span", "nearby-card__address", nearest.address));
        }

        const directions = document.createElement("a");
        directions.className = "nearby-card__directions";
        directions.href = `https://www.google.com/maps/dir/?api=1&origin=${origin.lat},${origin.lng}&destination=${nearest.lat},${nearest.lng}&travelmode=driving`;
        directions.target = "_blank";
        directions.rel = "noopener noreferrer";
        directions.textContent = "Get directions";
        card.append(directions);
      }

      results.append(card);
    });

    results.hidden = false;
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
      if (!data.services || typeof data.services !== "object") {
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

      status.textContent = "Searching for services within 10 km…";
      try {
        const data = await searchNearbyServices(origin.lat, origin.lng);
        renderResults(data.services, origin);
        if (window.ResponZaMap && typeof window.ResponZaMap.showNearbyServices === "function") {
          window.ResponZaMap.showNearbyServices(origin, data.services);
        }
        status.textContent = `Showing the nearest services within 10 km (${data.result_count} map results checked).`;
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
