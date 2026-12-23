// Live preview and save for theme, text size, and reduce-motion settings.

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("settings-form");
  if (!form) return;

  const api = window.ResponZaTheme || {};

  form.querySelectorAll('input[name="theme_preference"]').forEach((input) => {
    input.addEventListener("change", () => {
      if (input.checked && api.applyTheme) api.applyTheme(input.value, false);
    });
  });

  form.querySelectorAll('input[name="font_scale"]').forEach((input) => {
    input.addEventListener("change", () => {
      if (input.checked && api.applyFont) api.applyFont(input.value, false);
    });
  });

  const reduceMotion = document.getElementById("reduce_motion");
  if (reduceMotion && api.applyReduceMotion) {
    reduceMotion.addEventListener("change", () => {
      api.applyReduceMotion(reduceMotion.checked, false);
    });
  }

  // Keep the device copy in step with the saved account preference.
  form.addEventListener("submit", () => {
    const themeChecked = form.querySelector('input[name="theme_preference"]:checked');
    if (themeChecked && api.applyTheme) api.applyTheme(themeChecked.value, true);
    const fontChecked = form.querySelector('input[name="font_scale"]:checked');
    if (fontChecked && api.applyFont) api.applyFont(fontChecked.value, true);
    if (reduceMotion && api.applyReduceMotion) {
      api.applyReduceMotion(reduceMotion.checked, true);
    }
  });
});
