// ResponZa shared client-side enhancements

document.addEventListener("DOMContentLoaded", () => {
  // Update consent checkbox status label ("Allowed" / "Off") immediately on toggle
  document.querySelectorAll('.checkbox-group input[type="checkbox"]').forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const labelSpan = checkbox.closest(".checkbox-group")?.querySelector("span");
      if (labelSpan) {
        labelSpan.textContent = checkbox.checked ? "Allowed" : "Off";
      }
    });
  });
});
