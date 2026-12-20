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

  const profileToggle = document.getElementById("profile-toggle");
  const profileDropdown = document.getElementById("profile-dropdown");
  if (profileToggle && profileDropdown) {
    const closeProfileMenu = () => {
      profileDropdown.hidden = true;
      profileToggle.setAttribute("aria-expanded", "false");
    };

    profileToggle.addEventListener("click", (event) => {
      event.stopPropagation();
      const isExpanded = profileToggle.getAttribute("aria-expanded") === "true";
      profileToggle.setAttribute("aria-expanded", String(!isExpanded));
      profileDropdown.hidden = isExpanded;
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".profile-menu")) {
        closeProfileMenu();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !profileDropdown.hidden) {
        closeProfileMenu();
        profileToggle.focus();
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

  // Sign-out confirmation: ask "Do you really want to sign out?" before logging out.
  const logoutModal = document.getElementById("logout-confirm");
  if (logoutModal) {
    const yesBtn = document.getElementById("logout-confirm-yes");
    const noBtn = document.getElementById("logout-confirm-no");
    let pendingForm = null;
    let pendingHref = null;

    const openLogoutModal = (form, href) => {
      pendingForm = form || null;
      pendingHref = href || null;
      logoutModal.hidden = false;
      if (noBtn) noBtn.focus();
    };

    const closeLogoutModal = () => {
      pendingForm = null;
      pendingHref = null;
      logoutModal.hidden = true;
    };

    document.querySelectorAll("form").forEach((form) => {
      const action = (form.getAttribute("action") || "").toLowerCase();
      if (!action.endsWith("/logout")) return;
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        openLogoutModal(form, null);
      });
    });

    document.querySelectorAll("a[href]").forEach((link) => {
      const href = (link.getAttribute("href") || "").toLowerCase();
      if (!href.endsWith("/logout")) return;
      link.addEventListener("click", (event) => {
        event.preventDefault();
        openLogoutModal(null, link.getAttribute("href"));
      });
    });

    if (yesBtn) {
      yesBtn.addEventListener("click", () => {
        if (pendingForm) {
          pendingForm.submit();
        } else if (pendingHref) {
          window.location.assign(pendingHref);
        }
      });
    }

    if (noBtn) noBtn.addEventListener("click", closeLogoutModal);

    logoutModal.querySelectorAll("[data-logout-cancel]").forEach((el) => {
      el.addEventListener("click", closeLogoutModal);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !logoutModal.hidden) {
        closeLogoutModal();
      }
    });
  }
});