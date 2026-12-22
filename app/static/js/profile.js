// Profile photo picker preview and client-side checks.

document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("profile_photo");
  const preview = document.getElementById("profile-photo-preview");
  const status = document.getElementById("profile-photo-status");
  const removeBox = document.getElementById("remove_photo");
  if (!input) return;

  const MAX_BYTES = 5 * 1024 * 1024;
  const ALLOWED = ["image/jpeg", "image/png", "image/gif", "image/webp"];

  function setStatus(text, isError) {
    if (!status) return;
    status.textContent = text || "";
    status.classList.toggle("is-error", Boolean(isError));
  }

  input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    if (!file) {
      setStatus("");
      return;
    }

    if (ALLOWED.indexOf(file.type) === -1) {
      setStatus("Photo must be a JPG, PNG, GIF or WEBP image.", true);
      input.value = "";
      return;
    }

    if (file.size > MAX_BYTES) {
      setStatus("Photo must be 5 MB or smaller.", true);
      input.value = "";
      return;
    }

    if (removeBox) removeBox.checked = false;

    const reader = new FileReader();
    reader.onload = () => {
      if (!preview) return;
      preview.innerHTML = "";
      const img = document.createElement("img");
      img.src = reader.result;
      img.alt = "Selected profile photo preview";
      preview.appendChild(img);
    };
    reader.readAsDataURL(file);
    setStatus(`Selected: ${file.name}`);
  });
});
