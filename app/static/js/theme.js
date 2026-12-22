// Theme modes (light, dark, system, warm, high-contrast), font scale, reduce motion.

(function () {
  const THEME_KEY = "responza-theme";
  const FONT_KEY = "responza-font";
  const MOTION_KEY = "responza-reduce-motion";
  const RESOLVED_ATTR = "data-resolved-theme";
  const root = document.documentElement;

  const mediaDark = window.matchMedia
    ? window.matchMedia("(prefers-color-scheme: dark)")
    : null;

  function resolveTheme(mode) {
    if (mode === "system") {
      return mediaDark && mediaDark.matches ? "dark" : "light";
    }
    return mode || "light";
  }

  function applyTheme(mode, persist) {
    const cleanMode = ["light", "dark", "system", "warm", "high-contrast"].includes(mode)
      ? mode
      : "light";
    const resolved = resolveTheme(cleanMode);
    root.setAttribute("data-theme-mode", cleanMode);
    root.setAttribute("data-theme", resolved);
    root.setAttribute(RESOLVED_ATTR, resolved);
    if (persist) {
      try {
        localStorage.setItem(THEME_KEY, cleanMode);
      } catch (_err) {
        // Ignore storage errors.
      }
    }
    return cleanMode;
  }

  function applyFont(scale, persist) {
    const clean = scale === "large" ? "large" : "normal";
    root.setAttribute("data-font", clean);
    if (persist) {
      try {
        localStorage.setItem(FONT_KEY, clean);
      } catch (_err) {
        // Ignore storage errors.
      }
    }
  }

  function applyReduceMotion(enabled, persist) {
    root.setAttribute("data-reduce-motion", enabled ? "true" : "false");
    if (persist) {
      try {
        localStorage.setItem(MOTION_KEY, enabled ? "1" : "0");
      } catch (_err) {
        // Ignore storage errors.
      }
    }
  }

  // Initial load: the head script already resolved the saved or server theme.
  const initialMode =
    root.getAttribute("data-theme-mode") || root.getAttribute("data-theme") || "light";
  applyTheme(initialMode, false);
  if (mediaDark) {
    const onChange = () => {
      if (root.getAttribute("data-theme-mode") === "system") {
        applyTheme("system", false);
      }
    };
    if (mediaDark.addEventListener) mediaDark.addEventListener("change", onChange);
    else if (mediaDark.addListener) mediaDark.addListener(onChange);
  }

  function syncControls() {
    const mode = root.getAttribute("data-theme-mode");
    document.querySelectorAll("[data-theme-choice]").forEach((btn) => {
      btn.setAttribute(
        "aria-pressed",
        btn.getAttribute("data-theme-choice") === mode ? "true" : "false"
      );
    });
    const font = root.getAttribute("data-font");
    document.querySelectorAll("[data-font-choice]").forEach((btn) => {
      btn.setAttribute(
        "aria-pressed",
        btn.getAttribute("data-font-choice") === font ? "true" : "false"
      );
    });
    const motionOn = root.getAttribute("data-reduce-motion") === "true";
    document.querySelectorAll("[data-motion-toggle]").forEach((input) => {
      input.checked = motionOn;
    });
  }

  function bindAppearanceControls() {
    document.querySelectorAll("[data-theme-choice]").forEach((btn) => {
      btn.addEventListener("click", () => {
        applyTheme(btn.getAttribute("data-theme-choice"), true);
        syncControls();
      });
    });
    document.querySelectorAll("[data-font-choice]").forEach((btn) => {
      btn.addEventListener("click", () => {
        applyFont(btn.getAttribute("data-font-choice"), true);
        syncControls();
      });
    });
    document.querySelectorAll("[data-motion-toggle]").forEach((input) => {
      input.addEventListener("change", () => {
        applyReduceMotion(input.checked, true);
        syncControls();
      });
    });
    syncControls();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindAppearanceControls);
  } else {
    bindAppearanceControls();
  }

  // Keep public pages in step when the theme changes in another tab.
  window.addEventListener("storage", (event) => {
    if (root.getAttribute("data-auth") === "1") return;
    if (event.key === THEME_KEY && event.newValue) {
      applyTheme(event.newValue, false);
      syncControls();
    } else if (event.key === FONT_KEY && event.newValue) {
      applyFont(event.newValue, false);
      syncControls();
    } else if (event.key === MOTION_KEY && event.newValue !== null) {
      applyReduceMotion(event.newValue === "1", false);
      syncControls();
    }
  });

  window.ResponZaTheme = {
    applyTheme: applyTheme,
    applyFont: applyFont,
    applyReduceMotion: applyReduceMotion,
    syncControls: syncControls,
  };
})();
