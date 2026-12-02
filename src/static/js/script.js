// Shared client-side JavaScript for ResponZa

document.addEventListener("DOMContentLoaded", () => {
  // Immediately update "Allowed" / "Off" text when toggling consent checkboxes
  document.querySelectorAll('.checkbox-group input[type="checkbox"]').forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const labelSpan = checkbox.closest(".checkbox-group")?.querySelector("span");
      if (labelSpan) {
        labelSpan.textContent = checkbox.checked ? "Allowed" : "Off";
      }
    });
  });
});
