// Shared client-side JavaScript for ResponZa

document.addEventListener("DOMContentLoaded", () => {
  const notificationToggle = document.getElementById("notification-toggle");
  const notificationPanel = document.getElementById("notification-panel");
  if (notificationToggle && notificationPanel) {
    const closeNotifications = () => {
      notificationPanel.hidden = true;
      notificationToggle.setAttribute("aria-expanded", "false");
    };

    notificationToggle.addEventListener("click", () => {
      const isExpanded = notificationToggle.getAttribute("aria-expanded") === "true";
      notificationToggle.setAttribute("aria-expanded", String(!isExpanded));
      notificationPanel.hidden = isExpanded;
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".notification-menu")) {
        closeNotifications();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !notificationPanel.hidden) {
        closeNotifications();
        notificationToggle.focus();
      }
    });
  }

  // Immediately update "Allowed" / "Off" text when toggling consent checkboxes
  document.querySelectorAll('.checkbox-group input[type="checkbox"]').forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const labelSpan = checkbox.closest(".checkbox-group")?.querySelector("span");
      if (labelSpan) {
        labelSpan.textContent = checkbox.checked ? "Allowed" : "Off";
      }
    });
  });

  // Live "time since report" timer on the incident detail page
  const clock = document.getElementById("clock");
  if (clock) {
    const startedAt = Date.now() - Number(clock.dataset.elapsed || 0) * 1000;
    const renderClock = () => {
      const total = Math.floor((Date.now() - startedAt) / 1000);
      clock.textContent = `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
    };
    renderClock();
    setInterval(renderClock, 1000);
  }

  // Toast feedback for incident actions
  const toast = document.getElementById("toast");
  if (toast) {
    let toastTimer;
    document.querySelectorAll("[data-toast]").forEach((button) => {
      button.addEventListener("click", () => {
        toast.textContent = button.dataset.toast;
        toast.classList.add("show");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
      });
    });
  }
});