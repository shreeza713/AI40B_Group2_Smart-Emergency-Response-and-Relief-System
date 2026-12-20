// Theme modes (light, dark, system, warm, high-contrast), font scale, reduce motion.

(function () {
  const THEME_KEY = "responza-theme";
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
    root.setAttribute("data-theme-mode", cleanMode);
    root.setAttribute("data-theme", resolveTheme(cleanMode));
    root.setAttribute(RESOLVED_ATTR, resolveTheme(cleanMode));
    if (persist) {
      try {
        localStorage.setItem(THEME_KEY, cleanMode);
      } catch (_err) {
        // Ignore storage errors.
      }
    }
  }

  function applyFont(scale, persist) {
    const clean = scale === "large" ? "large" : "normal";
    root.setAttribute("data-font", clean);
    if (persist) {
      try {
        localStorage.setItem("responza-font", clean);
      } catch (_err) {
        // Ignore storage errors.
      }
    }
  }

  function applyReduceMotion(enabled, persist) {
    root.setAttribute("data-reduce-motion", enabled ? "true" : "false");
    if (persist) {
      try {
        localStorage.setItem("responza-reduce-motion", enabled ? "1" : "0");
      } catch (_err) {
        // Ignore storage errors.
      }
    }
  }

  // Initial load: the head script already resolved the saved or previewed theme.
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

  window.ResponZaTheme = {
    applyTheme: applyTheme,
    applyFont: applyFont,
    applyReduceMotion: applyReduceMotion,
  };
})();
