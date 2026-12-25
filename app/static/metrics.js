/* Admin response-time metrics dashboard logic */
(function () {
  "use strict";

  var form = document.getElementById("filters");
  var averageEl = document.getElementById("average");
  var statusEl = document.getElementById("status");
  var canvas = document.getElementById("trend");
  var exportButtons = document.querySelectorAll("button[data-format]");

  if (!form) {
    return;
  }

  var summaryUrl = (form.dataset.summaryUrl || "/admin/metrics/api/summary");
  var exportUrl = (form.dataset.exportUrl || "/admin/metrics/export");
  var chart = null;

  function filterParams() {
    var params = new URLSearchParams();
    var start = form.elements.start ? form.elements.start.value : "";
    var end = form.elements.end ? form.elements.end.value : "";
    var regionId = form.elements.region_id ? form.elements.region_id.value : "";
    var typeId = form.elements.type_id ? form.elements.type_id.value : "";
    var group = form.elements.group ? form.elements.group.value : "day";

    if (start) params.set("start", start);
    if (end) params.set("end", end);
    if (regionId) params.set("region_id", regionId);
    if (typeId) params.set("type_id", typeId);
    if (group) params.set("group", group);
    return params;
  }

  function syncFormFromUrl() {
    var params = new URLSearchParams(window.location.search);
    ["start", "end", "group"].forEach(function (name) {
      var input = form.elements[name];
      if (input && params.get(name)) {
        input.value = params.get(name);
      }
    });
    ["region_id", "type_id"].forEach(function (name) {
      var select = form.elements[name];
      if (select && params.get(name) !== null) {
        select.value = params.get(name);
      }
    });
  }

  function setStatus(text) {
    if (statusEl) statusEl.textContent = text;
  }

  function renderChart(labels, values) {
    if (!canvas || typeof Chart === "undefined") {
      return;
    }
    if (chart) {
      chart.destroy();
    }
    chart = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Average response time (seconds)",
            data: values,
            borderColor: "#1f6feb",
            backgroundColor: "rgba(31, 111, 235, 0.15)",
            fill: true,
            tension: 0.3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            title: { display: true, text: "Seconds" },
          },
        },
      },
    });
  }

  function refresh() {
    var params = filterParams();
    setStatus("Loading");
    if (averageEl) averageEl.textContent = "--:--";

    fetch(summaryUrl + "?" + params.toString(), {
      headers: { Accept: "application/json" },
      credentials: "same-origin",
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Request failed (" + response.status + ")");
        }
        return response.json();
      })
      .then(function (data) {
        if (averageEl) {
          averageEl.textContent = data.average_display || "--:--";
        }
        var count = typeof data.count === "number" ? data.count : 0;
        setStatus(
          count === 0
            ? "No incidents match these filters"
            : "Based on " + count + " incident" + (count === 1 ? "" : "s")
        );
        renderChart(data.labels || [], data.values || []);
      })
      .catch(function () {
        if (averageEl) averageEl.textContent = "--:--";
        setStatus("Could not load metrics");
        renderChart([], []);
      });
  }

  form.addEventListener("change", function () {
    refresh();
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    refresh();
  });

  form.addEventListener("reset", function () {
    window.setTimeout(refresh, 0);
  });

  exportButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      var format = button.getAttribute("data-format") || "csv";
      var params = filterParams();
      params.set("format", format);
      window.location.href = exportUrl + "?" + params.toString();
    });
  });

  syncFormFromUrl();
  refresh();
})();
