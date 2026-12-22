// Client-side GPS geolocation, live validation, and reference ID copy helper.

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("structured-emergency-form");
  const detectBtn = document.getElementById("detect-gps-btn");
  const clearGpsBtn = document.getElementById("clear-gps-btn");
  const gpsStatus = document.getElementById("gps-status");
  const latInput = document.getElementById("structured_latitude");
  const lngInput = document.getElementById("structured_longitude");
  const descInput = document.getElementById("structured_description");
  const descCounter = document.getElementById("description_counter");
  const descError = document.getElementById("description_error");

  function setGpsStatus(state, message) {
    if (!gpsStatus) return;
    gpsStatus.className = `gps-status gps-status--${state}`;
    gpsStatus.textContent = message;
  }

  if (detectBtn && latInput && lngInput) {
    detectBtn.addEventListener("click", () => {
      if (!navigator.geolocation) {
        setGpsStatus(
          "error",
          "Geolocation is not supported by your browser. Please enter the emergency location manually."
        );
        return;
      }

      detectBtn.disabled = true;
      detectBtn.textContent = "Detecting GPS...";
      setGpsStatus("loading", "Requesting GPS permission and reading current coordinates...");

      // GPS is optional, so errors leave the manual location field usable.
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const lat = position.coords.latitude.toFixed(6);
          const lng = position.coords.longitude.toFixed(6);
          latInput.value = lat;
          lngInput.value = lng;

          detectBtn.disabled = false;
          detectBtn.textContent = "Detect GPS Location";
          setGpsStatus(
            "success",
            `GPS detected (${lat}, ${lng}). Please verify or add a street/landmark in the location box above.`
          );
        },
        (error) => {
          detectBtn.disabled = false;
          detectBtn.textContent = "Detect GPS Location";

          if (error.code === error.PERMISSION_DENIED) {
            setGpsStatus(
              "error",
              "GPS permission was denied. You can still enter your emergency location manually and submit the report."
            );
          } else if (error.code === error.POSITION_UNAVAILABLE) {
            setGpsStatus(
              "error",
              "GPS signal is currently unavailable. Please type your location manually."
            );
          } else if (error.code === error.TIMEOUT) {
            setGpsStatus(
              "error",
              "GPS detection timed out. Please try again or enter your location manually."
            );
          } else {
            setGpsStatus(
              "error",
              "Unable to detect GPS coordinates. Please enter your location manually."
            );
          }
        },
        {
          enableHighAccuracy: true,
          timeout: 10000,
          maximumAge: 30000,
        }
      );
    });
  }

  if (clearGpsBtn && latInput && lngInput) {
    clearGpsBtn.addEventListener("click", () => {
      latInput.value = "";
      lngInput.value = "";
      setGpsStatus(
        "idle",
        "GPS coordinates cleared. You can enter a location manually or detect GPS again."
      );
    });
  }

  // Keep the character counter and inline error in sync with the server limits.
  if (descInput && descCounter) {
    const minLen = Number(descInput.getAttribute("minlength") || 15);
    const maxLen = Number(descInput.getAttribute("maxlength") || 3000);

    const updateCounter = () => {
      const len = descInput.value.trim().length;
      descCounter.textContent = `${len} / ${maxLen} characters (minimum ${minLen})`;
      if (descError) {
        if (len > 0 && len < minLen) {
          descError.textContent = `Please add at least ${minLen - len} more character(s).`;
        } else {
          descError.textContent = "";
        }
      }
    };

    updateCounter();
    descInput.addEventListener("input", updateCounter);
  }

  // Browser checks give quick feedback; the server validates the same fields again.
  if (form && descInput) {
    form.addEventListener("submit", (event) => {
      const typeEl = document.getElementById("structured_emergency_type");
      const locEl = document.getElementById("structured_location");
      const severityChecked = form.querySelector('input[name="severity"]:checked');
      const minLen = Number(descInput.getAttribute("minlength") || 15);
      const trimmedDesc = descInput.value.trim();

      if (!typeEl || !typeEl.value) {
        event.preventDefault();
        typeEl?.focus();
        setGpsStatus("error", "Please select an emergency type before submitting.");
        return;
      }

      if (!severityChecked) {
        event.preventDefault();
        setGpsStatus("error", "Please select a severity level (Low, Medium, High, or Critical).");
        return;
      }

      if (trimmedDesc.length < minLen) {
        event.preventDefault();
        if (descError) {
          descError.textContent = `Description must be at least ${minLen} characters.`;
        }
        descInput.focus();
        return;
      }

      if (!locEl || !locEl.value.trim()) {
        event.preventDefault();
        locEl?.focus();
        setGpsStatus("error", "Please enter the emergency location before submitting.");
      }
    });
  }

  const copyBtn = document.getElementById("copy-ref-btn");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      const targetId = copyBtn.getAttribute("data-copy-target");
      const refText = document.getElementById(targetId)?.textContent?.trim();
      if (!refText) return;

      // Fall back to selecting the text when clipboard access is blocked.
      try {
        await navigator.clipboard.writeText(refText);
        const original = copyBtn.textContent;
        copyBtn.textContent = "Copied!";
        setTimeout(() => {
          copyBtn.textContent = original;
        }, 2000);
      } catch (_err) {
        const range = document.createRange();
        const el = document.getElementById(targetId);
        if (el) {
          range.selectNodeContents(el);
          const sel = window.getSelection();
          sel?.removeAllRanges();
          sel?.addRange(range);
        }
      }
    });
  }
});
