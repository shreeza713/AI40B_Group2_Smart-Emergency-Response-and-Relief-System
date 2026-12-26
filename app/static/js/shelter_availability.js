document.addEventListener("DOMContentLoaded", function () {
  var page = document.querySelector(".shelter-page");
  if (!page) return;

  var feedUrl = page.getAttribute("data-availability-url");
  if (!feedUrl) return;

  var updatedEl = document.getElementById("shelter-updated");
  var refreshBtn = document.getElementById("shelter-refresh");
  var loading = false;

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatTime(value) {
    var date = new Date(value);
    if (Number.isNaN(date.getTime())) return "just now";
    return date.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  }

  function setText(id, value) {
    var element = document.getElementById(id);
    if (element && value != null) element.textContent = String(value);
  }

  function alternativesHtml(alternatives) {
    if (!alternatives || !alternatives.length) {
      return "<li>No nearby shelter has free beds right now.</li>";
    }
    return alternatives
      .map(function (alt) {
        var distance =
          alt.distance_km == null
            ? ""
            : " and " + escapeHtml(alt.distance_km) + " km away";
        return (
          "<li><a href=\"#shelter-" +
          escapeHtml(alt.id) +
          "\">" +
          escapeHtml(alt.name) +
          "</a> <span>" +
          escapeHtml(alt.available_beds) +
          " open beds" +
          distance +
          "</span></li>"
        );
      })
      .join("");
  }

  function updateCard(card, shelter) {
    var isFull = shelter.status === "full";
    card.classList.toggle("is-full", isFull);

    var capacityEl = card.querySelector('[data-role="capacity"]');
    var occupancyEl = card.querySelector('[data-role="occupancy"]');
    var availableEl = card.querySelector('[data-role="available"]');
    var percentEl = card.querySelector('[data-role="percent"]');
    var meterEl = card.querySelector('[data-role="meter"]');
    var statusEl = card.querySelector('[data-role="status"]');
    var alternativesEl = card.querySelector('[data-role="alternatives"]');
    var alternativesList = card.querySelector('[data-role="alternatives-list"]');

    if (capacityEl) capacityEl.textContent = String(shelter.capacity);
    if (occupancyEl) occupancyEl.textContent = String(shelter.occupancy);
    if (availableEl) availableEl.textContent = String(shelter.available_beds);
    if (percentEl) percentEl.textContent = shelter.occupancy_percent + "% occupied";
    if (meterEl) meterEl.style.width = shelter.occupancy_percent + "%";
    if (statusEl) {
      statusEl.textContent = isFull ? "Full" : "Open";
      statusEl.className = "pill " + (isFull ? "pill-red" : "pill-green");
    }
    if (alternativesEl) {
      alternativesEl.hidden = !isFull;
      if (alternativesList && isFull) {
        alternativesList.innerHTML = alternativesHtml(shelter.alternatives);
      }
    }
  }

  function refresh() {
    if (loading) return;
    loading = true;
    if (refreshBtn) refreshBtn.disabled = true;

    fetch(feedUrl, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      credentials: "same-origin",
    })
      .then(function (response) {
        if (!response.ok) throw new Error("request failed");
        return response.json();
      })
      .then(function (data) {
        var shelters = data.shelters || [];
        shelters.forEach(function (shelter) {
          var card = document.querySelector(
            '.shelter-card[data-shelter-id="' + Number(shelter.id) + '"]'
          );
          if (card) updateCard(card, shelter);
        });

        var summary = data.summary || {};
        setText("shelter-summary-count", summary.shelter_count);
        setText("shelter-summary-capacity", summary.total_capacity);
        setText("shelter-summary-occupancy", summary.total_occupancy);
        setText("shelter-summary-available", summary.available_beds);

        if (updatedEl) {
          updatedEl.textContent =
            "Updated " + formatTime(data.updated_at) + ". Refreshes every 5 seconds.";
        }
      })
      .catch(function () {
        if (updatedEl) {
          updatedEl.textContent = "Live update paused. Showing the last loaded counts.";
        }
      })
      .finally(function () {
        loading = false;
        if (refreshBtn) refreshBtn.disabled = false;
      });
  }

  if (refreshBtn) {
    refreshBtn.addEventListener("click", refresh);
  }
  window.setInterval(refresh, 5000);
});
