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
    if (statusEl) {
      statusEl.textContent = text;
    }
  }

  function setExportStatus(text) {
    if (exportStatus) {
      exportStatus.textContent = text;
    }
  }

  function setLoading(isLoading) {
    form.classList.toggle("is-loading", isLoading);
    form.setAttribute("aria-busy", isLoading ? "true" : "false");
    var page = document.querySelector("[data-metrics-page]");
    if (page) {
      page.classList.toggle("is-loading", isLoading);
    }
  }

  function validateDates() {
    var startInput = form.elements.start;
    var endInput = form.elements.end;
    var start = startInput ? startInput.value : "";
    var end = endInput ? endInput.value : "";
    var valid = !(start && end && start > end);

    if (startInput) {
      startInput.setAttribute("aria-invalid", valid ? "false" : "true");
    }
    if (endInput) {
      endInput.setAttribute("aria-invalid", valid ? "false" : "true");
    }
    if (!valid) {
      setStatus("Start date must be on or before the end date.");
    }
    return valid;
  }

  function clearNode(node) {
    if (!node) return;
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function makeCell(content, tagName) {
    var cell = document.createElement(tagName || "td");
    if (content && content.nodeType) {
      cell.appendChild(content);
    } else {
      cell.textContent = content === null || content === undefined ? "" : String(content);
    }
    return cell;
  }

  function appendEmptyRow(tbody, colspan, message) {
    var row = document.createElement("tr");
    var cell = makeCell(message);
    cell.colSpan = colspan;
    cell.className = "metrics-empty-cell";
    row.appendChild(cell);
    tbody.appendChild(row);
  }

  function renderTrendTable(trend) {
    var tbody = byId("trend-table-body");
    if (!tbody) return;
    clearNode(tbody);

    if (!trend || !trend.length) {
      appendEmptyRow(tbody, 3, "No trend data matches these filters.");
      return;
    }

    trend.forEach(function (item) {
      var row = document.createElement("tr");
      row.appendChild(makeCell(item.period));
      row.appendChild(makeCell(item.count));
      row.appendChild(makeCell(item.average_display || formatDuration(item.average_seconds)));
      tbody.appendChild(row);
    });
  }

  function renderBreakdown(tbodyId, items, emptyMessage) {
    var tbody = byId(tbodyId);
    if (!tbody) return;
    clearNode(tbody);

    if (!items || !items.length) {
      appendEmptyRow(tbody, 4, emptyMessage);
      return;
    }

    items.forEach(function (item) {
      var row = document.createElement("tr");
      var name = document.createElement("strong");
      name.textContent = item.name || "Unknown";
      row.appendChild(makeCell(name));
      row.appendChild(makeCell(item.count));
      row.appendChild(makeCell(item.average_display || formatDuration(item.average_seconds)));

      var share = Math.max(0, Math.min(100, Number(item.share) || 0));
      var wrap = document.createElement("div");
      wrap.className = "metrics-share";
      var bar = document.createElement("span");
      bar.className = "metrics-share__bar";
      bar.setAttribute("aria-hidden", "true");
      var fill = document.createElement("i");
      fill.style.width = share + "%";
      bar.appendChild(fill);
      wrap.appendChild(bar);
      var shareText = document.createElement("span");
      shareText.textContent = share + "%";
      wrap.appendChild(shareText);
      row.appendChild(makeCell(wrap));

      tbody.appendChild(row);
    });
  }

  function renderRecent(rows) {
    var tbody = byId("recent-table-body");
    if (!tbody) return;
    clearNode(tbody);

    if (!rows || !rows.length) {
      appendEmptyRow(tbody, 5, "No completed incidents match these filters.");
      return;
    }

    rows.forEach(function (item) {
      var row = document.createElement("tr");
      row.appendChild(makeCell(item.reported_at));
      row.appendChild(makeCell(item.responded_at));
      row.appendChild(makeCell(item.region_name));
      row.appendChild(makeCell(item.incident_type_name));

      var pill = document.createElement("span");
      pill.className = "pill pill-cream";
      pill.textContent = item.response_display || formatDuration(item.response_seconds);
      row.appendChild(makeCell(pill));
      tbody.appendChild(row);
    });
  }

  function shouldReduceMotion() {
    var html = document.documentElement;
    if (html.getAttribute("data-reduce-motion") === "true") {
      return true;
    }
    return typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function renderChart(labels, values, trend) {
    if (chartEmpty) {
      chartEmpty.hidden = Boolean(labels && labels.length);
    }
    if (statusEl) statusEl.textContent = text;
  }

  function renderChart(labels, values) {
    if (!canvas || typeof Chart === "undefined") {
      return;
    }
    if (chart) {
      chart.destroy();
      chart = null;
    }
    if (!labels || !labels.length) {
      return;
    }

    }
    chart = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Average response time",
            data: values,
            borderColor: "#2c6bed",
            backgroundColor: "rgba(44, 107, 237, 0.14)",
            pointBackgroundColor: "#2c6bed",
            pointBorderColor: "#ffffff",
            pointRadius: 4,
            pointHoverRadius: 6,
            borderWidth: 2,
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
        animation: shouldReduceMotion() ? false : { duration: 280 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function (context) {
                var value = context.parsed.y;
                return "Average: " + formatDuration(value);
              },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 10 },
          },
          y: {
            beginAtZero: true,
            title: { display: true, text: "Response time (mm:ss)" },
            ticks: {
              callback: function (value) {
                return formatDuration(value);
              },
            },
          },
        },
      },
    });
  }

  function renderSummary(data) {
    var count = typeof data.count === "number" ? data.count : 0;
    var displayAverage = data.average_display || formatDuration(data.average_seconds);
    var fastest = data.fastest_display || data.min_display || "--:--";
    var slowest = data.slowest_display || data.max_display || "--:--";

    setText("metric-average", displayAverage);
    setText("metric-count", count);
    setText("metric-fastest", fastest);
    setText("metric-slowest", slowest);
    setText("metric-median", data.median_display || "--:--");
    setText("metric-p90", data.p90_display || "--:--");
    setText("metric-updated", data.generated_at || "");

    var group = (data.group || (form.elements.group ? form.elements.group.value : "day"));
    setText("trend-pill", group.charAt(0).toUpperCase() + group.slice(1) + " grouping");
    setText(
      "status",
      count === 0
        ? "No incidents match these filters"
        : "Based on " + count + " incident" + (count === 1 ? "" : "s")
    );

    var regionItems = data.by_region || [];
    var typeItems = data.by_incident_type || [];
    setText("region-count", regionItems.length + (regionItems.length === 1 ? " group" : " groups"));
    setText("type-count", typeItems.length + (typeItems.length === 1 ? " group" : " groups"));
    setText("recent-count", count + " total");

    renderTrendTable(data.trend || []);
    renderBreakdown("region-table-body", regionItems, "No regional data matches these filters.");
    renderBreakdown("type-table-body", typeItems, "No incident type data matches these filters.");
    renderRecent(data.recent || []);
    renderChart(data.labels || [], data.values || [], data.trend || []);
  }

  function handleError() {
    setText("metric-average", "--:--");
    setText("metric-count", 0);
    setText("metric-fastest", "--:--");
    setText("metric-slowest", "--:--");
    setText("metric-median", "--:--");
    setText("metric-p90", "--:--");
    setStatus("Could not load response time metrics.");
    renderTrendTable([]);
    renderBreakdown("region-table-body", [], "No regional data matches these filters.");
    renderBreakdown("type-table-body", [], "No incident type data matches these filters.");
    renderRecent([]);
    renderChart([], [], []);
  }

  function updateUrl(params) {
    if (!window.history || !window.history.replaceState) {
      return;
    }
    var query = params.toString();
    var nextUrl = window.location.pathname + (query ? "?" + query : "");
    window.history.replaceState({}, "", nextUrl);
  }

  function refresh() {
    if (!validateDates()) {
      return;
    }
    var params = filterParams();
    if (controller) {
      controller.abort();
    }
    controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    var currentRequest = ++requestId;

    setLoading(true);
    setStatus("Loading response time metrics...");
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
      signal: controller ? controller.signal : undefined,
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().catch(function () { return {}; }).then(function (payload) {
            throw new Error(payload.error || "Request failed (" + response.status + ")");
          });
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Request failed (" + response.status + ")");
        }
        return response.json();
      })
      .then(function (data) {
        if (currentRequest !== requestId) {
          return;
        }
        renderSummary(data);
        updateUrl(params);
      })
      .catch(function (error) {
        if (error && error.name === "AbortError") {
          return;
        }
        if (currentRequest !== requestId) {
          return;
        }
        handleError();
      })
      .finally(function () {
        if (currentRequest === requestId) {
          setLoading(false);
        }
      });
  }

  function formatDateInput(dateValue) {
    var year = dateValue.getFullYear();
    var month = String(dateValue.getMonth() + 1).padStart(2, "0");
    var day = String(dateValue.getDate()).padStart(2, "0");
    return year + "-" + month + "-" + day;
  }

  function presetRange(preset) {
    var today = new Date();
    today.setHours(0, 0, 0, 0);
    var start = new Date(today.getTime());
    var end = new Date(today.getTime());

    if (preset === "7d") {
      start.setDate(today.getDate() - 6);
    } else if (preset === "30d") {
      start.setDate(today.getDate() - 29);
    } else if (preset === "month") {
      start = new Date(today.getFullYear(), today.getMonth(), 1);
    }
    return [formatDateInput(start), formatDateInput(end)];
  }

  function updatePresetState() {
    if (!presetButtons.length) {
      return;
    }
    var start = form.elements.start ? form.elements.start.value : "";
    var end = form.elements.end ? form.elements.end.value : "";

    presetButtons.forEach(function (button) {
      var preset = button.getAttribute("data-preset");
      var range = presetRange(preset);
      var active = start === range[0] && end === range[1];
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function buildExportUrl(format) {
    var params = filterParams();
    params.set("format", format);
    return exportUrl + "?" + params.toString();
  }

  form.addEventListener("change", function () {
    updatePresetState();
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
    window.setTimeout(function () {
      validateDates();
      updatePresetState();
      refresh();
    }, 0);
  });

  presetButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      var range = presetRange(button.getAttribute("data-preset"));
      if (form.elements.start) form.elements.start.value = range[0];
      if (form.elements.end) form.elements.end.value = range[1];
      updatePresetState();
      refresh();
    });
  });

  exportButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      if (!validateDates()) {
        setExportStatus("Fix the date range before exporting.");
        return;
      }
      var format = button.getAttribute("data-format") || "csv";
      setExportStatus("Preparing " + format.toUpperCase() + " export...");
      window.location.href = buildExportUrl(format);
      var format = button.getAttribute("data-format") || "csv";
      var params = filterParams();
      params.set("format", format);
      window.location.href = exportUrl + "?" + params.toString();
    });
  });

  syncFormFromUrl();
  updatePresetState();
  refresh();
})();
