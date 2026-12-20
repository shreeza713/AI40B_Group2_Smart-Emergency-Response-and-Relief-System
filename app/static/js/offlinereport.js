// Client-side offline queue, SMS link builder, auto sync, and battery-saver mode.

document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("offline-report-app");
  if (!root) return;

  const QUEUE_KEY = "responza_offline_report_queue";
  const BATTERY_KEY = "responza_battery_saver";
  const SYNC_URL = root.dataset.syncUrl;
  const SMS_NUMBER = root.dataset.smsNumber || "";
  const serverBatterySaver = root.dataset.batterySaver === "1";

  const form = document.getElementById("offline-report-form");
  const statusBanner = document.getElementById("offline-status");
  const statusText = document.getElementById("offline-status-text");
  const formMessage = document.getElementById("offline-form-message");
  const syncMessage = document.getElementById("sync-message");
  const syncBtn = document.getElementById("sync-now-btn");
  const smsLink = document.getElementById("sms-report-link");
  const smsMessage = document.getElementById("sms_message");
  const queuedBox = document.getElementById("queued-reports");
  const queuedList = document.getElementById("queued-reports-list");
  const batteryToggle = document.getElementById("battery-saver-toggle");
  const batteryState = document.getElementById("battery-saver-state");

  let syncTimer = null;

  function getCsrfToken() {
    const input = document.querySelector('input[name="csrf_token"]');
    return input ? input.value : "";
  }

  function readQueue() {
    try {
      const raw = localStorage.getItem(QUEUE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch (_err) {
      return [];
    }
  }

  function writeQueue(queue) {
    try {
      localStorage.setItem(QUEUE_KEY, JSON.stringify(queue));
    } catch (_err) {
      // Storage can be full or blocked; the report stays in the form.
    }
  }

  function batterySaverOn() {
    const stored = localStorage.getItem(BATTERY_KEY);
    if (stored === "1" || stored === "0") return stored === "1";
    return serverBatterySaver;
  }

  function setMessage(element, text, isError) {
    if (!element) return;
    element.textContent = text || "";
    element.classList.toggle("is-error", Boolean(isError));
  }

  function renderQueue() {
    if (!queuedBox || !queuedList) return;
    const queue = readQueue();
    queuedList.innerHTML = "";
    if (queue.length === 0) {
      queuedBox.hidden = true;
      return;
    }
    queuedBox.hidden = false;
    queue.forEach((item) => {
      const li = document.createElement("li");
      const etype = item.emergency_type || "Other";
      const location = item.location || "";
      li.textContent = `${etype} · ${location} · saved ${item.created_at || ""}`;
      queuedList.appendChild(li);
    });
  }

  function updateConnectionStatus() {
    const online = navigator.onLine;
    if (statusBanner) {
      statusBanner.classList.toggle("offline-status--online", online);
      statusBanner.classList.toggle("offline-status--offline", !online);
    }
    if (statusText) {
      if (online) {
        statusText.textContent = "Connected. Offline reports sync automatically.";
      } else {
        statusText.textContent =
          "No internet connection. Reports are saved on this device and sync when connection returns.";
      }
    }
    return online;
  }

  function buildSmsHref() {
    if (!smsLink) return;
    const text = smsMessage ? smsMessage.value.trim() : smsLink.dataset.defaultBody || "";
    smsLink.href = `sms:${SMS_NUMBER}?body=${encodeURIComponent(text)}`;
  }

  async function syncQueue(manual) {
    const queue = readQueue();
    if (!navigator.onLine) {
      if (manual) setMessage(syncMessage, "Still offline. Reports stay on this device.", true);
      return;
    }
    if (queue.length === 0) {
      if (manual) setMessage(syncMessage, "No queued reports on this device.");
      return;
    }

    try {
      const response = await fetch(SYNC_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
          "X-Requested-With": "XMLHttpRequest",
        },
        body: JSON.stringify({ reports: queue }),
      });
      const data = await response.json();
      if (data.ok) {
        writeQueue([]);
        renderQueue();
        setMessage(syncMessage, data.message || `Synced ${data.synced_count} report(s).`);
        setTimeout(() => window.location.reload(), 900);
      } else {
        setMessage(syncMessage, data.message || "Could not sync queued reports.", true);
      }
    } catch (_err) {
      setMessage(syncMessage, "Sync failed. Reports stay on this device.", true);
    }
  }

  function startBackgroundSync() {
    stopBackgroundSync();
    if (batterySaverOn()) return;
    // Normal mode checks for queued reports every 30 seconds.
    syncTimer = window.setInterval(() => {
      if (navigator.onLine && readQueue().length > 0) syncQueue(false);
    }, 30000);
  }

  function stopBackgroundSync() {
    if (syncTimer) {
      window.clearInterval(syncTimer);
      syncTimer = null;
    }
  }

  function applyBatterySaverUi(enabled) {
    document.body.classList.toggle("battery-saver-on", enabled);
    if (batteryToggle) batteryToggle.checked = enabled;
    if (batteryState) {
      batteryState.textContent = enabled ? "On" : "Off";
      batteryState.className = `pill ${enabled ? "pill-green" : "pill-cream"}`;
    }
    if (enabled) {
      stopBackgroundSync();
    } else {
      startBackgroundSync();
    }
  }

  if (form) {
    form.addEventListener("submit", (event) => {
      if (navigator.onLine) return;
      event.preventDefault();

      const emergencyType = form.querySelector('[name="emergency_type"]').value;
      const location = form.querySelector('[name="location"]').value.trim();
      const description = form.querySelector('[name="description"]').value.trim();
      const contactPhone = form.querySelector('[name="contact_phone"]').value.trim();

      if (!emergencyType || !location || !description) {
        setMessage(formMessage, "Please complete the emergency type, location, and description.", true);
        return;
      }

      const queue = readQueue();
      queue.push({
        emergency_type: emergencyType,
        location,
        description,
        contact_phone: contactPhone,
        created_at: new Date().toLocaleString(),
      });
      writeQueue(queue);
      renderQueue();
      form.reset();
      setMessage(
        formMessage,
        "Report saved on this device. It will sync and be marked Pending Verification when connection returns."
      );
    });
  }

  if (smsMessage) {
    smsMessage.addEventListener("input", buildSmsHref);
  }

  if (batteryToggle) {
    batteryToggle.addEventListener("change", () => {
      const enabled = batteryToggle.checked;
      try {
        localStorage.setItem(BATTERY_KEY, enabled ? "1" : "0");
      } catch (_err) {
        // Ignore storage errors.
      }
      applyBatterySaverUi(enabled);
    });
  }

  if (syncBtn) {
    syncBtn.addEventListener("click", () => syncQueue(true));
  }

  window.addEventListener("online", () => {
    updateConnectionStatus();
    if (readQueue().length > 0) syncQueue(false);
  });
  window.addEventListener("offline", updateConnectionStatus);

  applyBatterySaverUi(batterySaverOn());
  updateConnectionStatus();
  renderQueue();
  buildSmsHref();

  // Sync any reports left on the device as soon as the page opens online.
  if (navigator.onLine && readQueue().length > 0) syncQueue(false);
});
