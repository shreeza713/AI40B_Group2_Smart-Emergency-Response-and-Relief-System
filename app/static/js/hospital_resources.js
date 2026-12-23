// Frontend interactivity for US 6.3 – Real-Time Hospital & Resource Availability (Static Demo Data)
document.addEventListener("DOMContentLoaded", () => {
  const dataEl = document.getElementById("hr-static-data");
  if (!dataEl) return;

  let dataset;
  try {
    dataset = JSON.parse(dataEl.textContent || "{}");
  } catch {
    return;
  }

  const hospitals = Array.isArray(dataset.hospitals) ? dataset.hospitals : [];
  const bloodTypes = Array.isArray(dataset.blood_types) ? dataset.blood_types : [];

  const searchInput = document.getElementById("hr-search-input");
  const availFilter = document.getElementById("hr-availability-filter");
  const capacityFilter = document.getElementById("hr-capacity-filter");
  const resetBtn = document.getElementById("hr-reset-filters");
  const emptyResetBtn = document.getElementById("hr-empty-reset-btn");
  const clearFocusBtn = document.getElementById("hr-clear-hospital-focus");
  const refreshBtn = document.getElementById("hr-refresh-btn");
  const lastUpdatedEl = document.getElementById("hr-last-updated");

  const hospitalCards = Array.from(document.querySelectorAll("[data-hospital-card]"));
  const hospitalRows = Array.from(document.querySelectorAll("[data-hospital-row]"));
  const hospitalEmptyEl = document.getElementById("hr-hospital-empty");
  const hospitalCountEl = document.getElementById("hr-hospital-results-count");

  const bloodHospitalSelect = document.getElementById("hr-blood-hospital-select");
  const bloodScopeLabel = document.getElementById("hr-blood-scope-label");
  const bloodCards = Array.from(document.querySelectorAll("[data-blood-type]"));

  const ambFilterButtons = Array.from(document.querySelectorAll("[data-amb-status-filter]"));
  const ambulanceRows = Array.from(document.querySelectorAll("[data-ambulance-row]"));
  const ambulanceEmptyEl = document.getElementById("hr-ambulance-empty");

  const summaryAvailBeds = document.getElementById("summary-available-beds");
  const summaryBedsSub = document.getElementById("summary-beds-sub");
  const summaryAvailAmb = document.getElementById("summary-available-amb");
  const summaryAmbSub = document.getElementById("summary-amb-sub");
  const summaryTotalBlood = document.getElementById("summary-total-blood");
  const summaryHospitalCount = document.getElementById("summary-hospital-count");
  const summaryHospitalSub = document.getElementById("summary-hospital-sub");

  let focusedHospitalId = null;
  let activeAmbStatus = "all";

  const matchesAvailability = (hospital, mode) => {
    if (mode === "beds-available") return hospital.available_beds >= 20;
    if (mode === "ambulance-ready") return hospital.available_ambulances > 0;
    if (mode === "limited") return hospital.available_beds < 15;
    return true;
  };

  const renderBloodStock = (hospitalId) => {
    const isSingle = Boolean(hospitalId && hospitalId !== "all");
    const targetHospital = isSingle
      ? hospitals.find((h) => h.id === hospitalId)
      : null;

    if (bloodScopeLabel) {
      bloodScopeLabel.textContent = targetHospital
        ? `Showing stock at ${targetHospital.name} (units)`
        : `Network-wide inventory across all ${hospitals.length} hospitals (units)`;
    }

    const lowThresh = targetHospital ? 10 : 60;
    const critThresh = targetHospital ? 4 : 25;
    const maxScale = targetHospital ? 30 : 140;

    bloodCards.forEach((card) => {
      const bt = card.dataset.bloodType;
      if (!bt || !bloodTypes.includes(bt)) return;

      const units = targetHospital
        ? Number(targetHospital.blood_stock[bt] || 0)
        : hospitals.reduce((acc, h) => acc + Number(h.blood_stock[bt] || 0), 0);

      let statusText = "Critical";
      let statusClass = "critical";
      let pillClass = "pill-red";
      let barClass = "critical";

      if (units >= lowThresh) {
        statusText = "Sufficient";
        statusClass = "sufficient";
        pillClass = "pill-green";
        barClass = "normal";
      } else if (units >= critThresh) {
        statusText = "Low";
        statusClass = "low";
        pillClass = "pill-amber";
        barClass = "high";
      }

      card.classList.remove("hr-blood-card--sufficient", "hr-blood-card--low", "hr-blood-card--critical");
      card.classList.add(`hr-blood-card--${statusClass}`);

      const badgeEl = card.querySelector("[data-blood-badge]");
      if (badgeEl) {
        badgeEl.textContent = statusText;
        badgeEl.className = `pill ${pillClass}`;
      }

      const unitsEl = card.querySelector("[data-blood-units]");
      if (unitsEl) {
        unitsEl.textContent = String(units);
      }

      const barEl = card.querySelector("[data-blood-bar]");
      if (barEl) {
        const pct = Math.min(100, Math.round((units / maxScale) * 100));
        barEl.style.width = `${pct}%`;
        barEl.className = `hr-progress-fill hr-progress-fill--${barClass}`;
      }
    });
  };

  const applyAmbulanceFilters = () => {
    let visibleCount = 0;
    ambulanceRows.forEach((row) => {
      const rowHospital = row.dataset.hospitalId;
      const rowStatus = row.dataset.ambulanceStatus;
      const matchesHospital = !focusedHospitalId || rowHospital === focusedHospitalId;
      const matchesStatus = activeAmbStatus === "all" || rowStatus === activeAmbStatus;
      const show = matchesHospital && matchesStatus;
      row.hidden = !show;
      if (show) visibleCount += 1;
    });

    if (ambulanceEmptyEl) {
      ambulanceEmptyEl.hidden = visibleCount > 0;
    }
  };

  const updateSummaryForVisible = (visibleHospitals) => {
    const list = visibleHospitals.length ? visibleHospitals : [];
    const totalBeds = list.reduce((s, h) => s + h.total_beds, 0);
    const occupiedBeds = list.reduce((s, h) => s + h.occupied_beds, 0);
    const availableBeds = list.reduce((s, h) => s + h.available_beds, 0);
    const pct = totalBeds ? Math.round((occupiedBeds / totalBeds) * 100) : 0;

    const totalAmb = list.reduce((s, h) => s + h.total_ambulances, 0);
    const availAmb = list.reduce((s, h) => s + h.available_ambulances, 0);
    const dispAmb = list.reduce((s, h) => s + h.dispatched_ambulances, 0);
    const maintAmb = list.reduce((s, h) => s + h.maintenance_ambulances, 0);

    const totalBlood = list.reduce(
      (s, h) =>
        s +
        bloodTypes.reduce((bs, bt) => bs + Number(h.blood_stock[bt] || 0), 0),
      0
    );

    const normalCount = list.filter((h) => h.capacity_status === "Normal").length;
    const highCount = list.filter((h) => h.capacity_status === "High").length;
    const criticalCount = list.filter((h) => h.capacity_status === "Critical").length;

    if (summaryAvailBeds) summaryAvailBeds.textContent = String(availableBeds);
    if (summaryBedsSub) {
      summaryBedsSub.textContent = `${occupiedBeds} occupied of ${totalBeds} total (${pct}%)`;
    }
    if (summaryAvailAmb) summaryAvailAmb.textContent = String(availAmb);
    if (summaryAmbSub) {
      summaryAmbSub.textContent = `${dispAmb} dispatched · ${maintAmb} maintenance · ${totalAmb} total`;
    }
    if (summaryTotalBlood) summaryTotalBlood.textContent = String(totalBlood);
    if (summaryHospitalCount) summaryHospitalCount.textContent = String(list.length);
    if (summaryHospitalSub) {
      summaryHospitalSub.textContent = `${normalCount} Normal · ${highCount} High · ${criticalCount} Critical`;
    }
  };

  const applyHospitalFilters = () => {
    const query = (searchInput?.value || "").trim().toLowerCase();
    const availMode = availFilter?.value || "all";
    const capMode = capacityFilter?.value || "all";

    const visibleIds = new Set();
    const visibleHospitals = [];

    hospitals.forEach((h) => {
      const haystack = `${h.name} ${h.location} ${h.district}`.toLowerCase();
      const matchesQuery = !query || haystack.includes(query);
      const matchesAvail = matchesAvailability(h, availMode);
      const matchesCap = capMode === "all" || h.capacity_status.toLowerCase() === capMode;

      if (matchesQuery && matchesAvail && matchesCap) {
        visibleIds.add(h.id);
        visibleHospitals.push(h);
      }
    });

    hospitalCards.forEach((card) => {
      const id = card.dataset.hospitalId;
      card.hidden = !visibleIds.has(id);
      card.classList.toggle("is-focused", focusedHospitalId === id);
    });

    hospitalRows.forEach((row) => {
      const id = row.dataset.hospitalRow;
      row.hidden = !visibleIds.has(id);
    });

    if (hospitalEmptyEl) {
      hospitalEmptyEl.hidden = visibleHospitals.length > 0;
    }

    if (hospitalCountEl) {
      hospitalCountEl.textContent = `Showing ${visibleHospitals.length} of ${hospitals.length} hospitals`;
    }

    if (focusedHospitalId && !visibleIds.has(focusedHospitalId)) {
      focusedHospitalId = null;
      if (bloodHospitalSelect) bloodHospitalSelect.value = "all";
      renderBloodStock("all");
      applyAmbulanceFilters();
    }

    if (clearFocusBtn) {
      clearFocusBtn.hidden = !focusedHospitalId;
    }

    updateSummaryForVisible(visibleHospitals);
  };

  const focusHospital = (hospitalId) => {
    focusedHospitalId = focusedHospitalId === hospitalId ? null : hospitalId;
    hospitalCards.forEach((card) => {
      card.classList.toggle("is-focused", card.dataset.hospitalId === focusedHospitalId);
    });
    if (clearFocusBtn) {
      clearFocusBtn.hidden = !focusedHospitalId;
    }
    if (bloodHospitalSelect) {
      bloodHospitalSelect.value = focusedHospitalId || "all";
    }
    renderBloodStock(focusedHospitalId || "all");
    applyAmbulanceFilters();
  };

  const resetAll = () => {
    if (searchInput) searchInput.value = "";
    if (availFilter) availFilter.value = "all";
    if (capacityFilter) capacityFilter.value = "all";
    focusedHospitalId = null;
    activeAmbStatus = "all";
    ambFilterButtons.forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.ambStatusFilter === "all");
    });
    if (bloodHospitalSelect) bloodHospitalSelect.value = "all";
    renderBloodStock("all");
    applyHospitalFilters();
    applyAmbulanceFilters();
  };

  if (searchInput) searchInput.addEventListener("input", applyHospitalFilters);
  if (availFilter) availFilter.addEventListener("change", applyHospitalFilters);
  if (capacityFilter) capacityFilter.addEventListener("change", applyHospitalFilters);
  if (resetBtn) resetBtn.addEventListener("click", resetAll);
  if (emptyResetBtn) emptyResetBtn.addEventListener("click", resetAll);

  if (clearFocusBtn) {
    clearFocusBtn.addEventListener("click", () => {
      focusedHospitalId = null;
      if (bloodHospitalSelect) bloodHospitalSelect.value = "all";
      renderBloodStock("all");
      applyHospitalFilters();
      applyAmbulanceFilters();
    });
  }

  hospitalCards.forEach((card) => {
    card.setAttribute("tabindex", "0");
    card.addEventListener("click", () => focusHospital(card.dataset.hospitalId));
    card.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        focusHospital(card.dataset.hospitalId);
      }
    });
  });

  if (bloodHospitalSelect) {
    bloodHospitalSelect.addEventListener("change", (event) => {
      const val = event.target.value;
      focusedHospitalId = val === "all" ? null : val;
      hospitalCards.forEach((card) => {
        card.classList.toggle("is-focused", card.dataset.hospitalId === focusedHospitalId);
      });
      if (clearFocusBtn) {
        clearFocusBtn.hidden = !focusedHospitalId;
      }
      renderBloodStock(val);
      applyAmbulanceFilters();
    });
  }

  ambFilterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeAmbStatus = btn.dataset.ambStatusFilter || "all";
      ambFilterButtons.forEach((item) => {
        item.classList.toggle("is-active", item === btn);
      });
      applyAmbulanceFilters();
    });
  });

  if (refreshBtn && lastUpdatedEl) {
    refreshBtn.addEventListener("click", () => {
      const now = new Date();
      const hh = String(now.getHours()).padStart(2, "0");
      const mm = String(now.getMinutes()).padStart(2, "0");
      const ss = String(now.getSeconds()).padStart(2, "0");
      lastUpdatedEl.textContent = `Demo Feed · Synced at ${hh}:${mm}:${ss}`;
    });
  }
});
