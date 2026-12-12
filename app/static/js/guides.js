// Client-side UI helpers for Preparedness Guides & Training.

document.addEventListener("DOMContentLoaded", () => {
  // Download feedback banner
  const feedbackEl = document.getElementById("guide-download-feedback");
  document.querySelectorAll(".js-guide-download").forEach((link) => {
    link.addEventListener("click", () => {
      if (!feedbackEl) return;
      const title = link.getAttribute("data-guide-title") || "preparedness resource";
      feedbackEl.textContent = `Preparing offline download for "${title}"...`;
      feedbackEl.style.display = "block";
      setTimeout(() => {
        feedbackEl.textContent = `Download started for "${title}". You can view the saved file offline.`;
      }, 450);
    });
  });

  // Dynamic guidance on Admin Add / Edit Resource form based on Resource Format
  const formatSelect = document.getElementById("guide_resource_type");
  const fileInput = document.getElementById("guide_file");
  const fileLabel = document.getElementById("guide-file-label");
  const fileHelp = document.getElementById("guide-file-help");
  const contentGroup = document.getElementById("guide-content-group");
  const contentLabel = document.getElementById("guide-content-label");
  const contentInput = document.getElementById("guide_content");
  const contentHelp = document.getElementById("guide-content-help");

  function syncFormatFields() {
    if (!formatSelect) return;
    const fmt = formatSelect.value;

    if (fmt === "Text") {
      if (fileInput) fileInput.setAttribute("accept", ".pdf");
      if (fileLabel) fileLabel.textContent = "Optional PDF Upload (or auto-generated from text)";
      if (fileHelp) {
        fileHelp.textContent = "Optional PDF file (max 15 MB). If omitted, RespONZa automatically generates a downloadable PDF from your written instructions.";
      }
      if (contentGroup) contentGroup.style.display = "flex";
      if (contentLabel) contentLabel.textContent = "Step-by-Step Guide Content *";
      if (contentInput) {
        contentInput.setAttribute(
          "placeholder",
          "# Before an Emergency\n1. Prepare an emergency kit...\n\n# During an Emergency\n1. Stay calm and move to safety..."
        );
      }
      if (contentHelp) {
        contentHelp.textContent = "Lines starting with # or ending with : become headings. Numbered (1.) or bulleted (-) lines become step-by-step instructions.";
      }
    } else if (fmt === "Video") {
      if (fileInput) fileInput.setAttribute("accept", ".mp4,.webm,.mov");
      if (fileLabel) fileLabel.textContent = "Authorized Video File Upload (MP4, WEBM, MOV)";
      if (fileHelp) {
        fileHelp.textContent = "Upload a downloadable video file (max 40 MB) OR provide a supported video link below.";
      }
      if (contentGroup) contentGroup.style.display = "flex";
      if (contentLabel) contentLabel.textContent = "Supported Video URL (optional if uploading a file)";
      if (contentInput) {
        contentInput.setAttribute(
          "placeholder",
          "https://www.youtube.com/watch?v=... or direct https:// video URL"
        );
      }
      if (contentHelp) {
        contentHelp.textContent = "Provide an https:// video link or upload an authorized video file above for offline download.";
      }
    } else if (fmt === "Infographic") {
      if (fileInput) fileInput.setAttribute("accept", ".png,.jpg,.jpeg,.webp");
      if (fileLabel) fileLabel.textContent = "Infographic Image Upload (PNG, JPG, WEBP) *";
      if (fileHelp) {
        fileHelp.textContent = "Upload a clear infographic image (PNG, JPG, JPEG, or WEBP, max 10 MB).";
      }
      if (contentGroup) contentGroup.style.display = "none";
    }
  }

  if (formatSelect) {
    syncFormatFields();
    formatSelect.addEventListener("change", syncFormatFields);
  }
});
