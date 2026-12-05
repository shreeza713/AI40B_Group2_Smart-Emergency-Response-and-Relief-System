(function () {
  var form = document.getElementById("media-form");
  var input = document.getElementById("media-files");
  if (!form || !input) return;

  var summary = document.getElementById("file-summary");
  var thumbRow = document.getElementById("thumb-row");
  var progressBox = document.getElementById("upload-progress");
  var progressFill = document.getElementById("progress-fill");
  var progressText = document.getElementById("progress-text");
  var uploadBtn = document.getElementById("upload-btn");

  var MAX_PHOTOS = 3;
  var MAX_PHOTO_BYTES = 10 * 1024 * 1024;
  var MAX_VIDEO_BYTES = 25 * 1024 * 1024;
  var PHOTO_EXT = ["jpg", "jpeg", "png", "webp"];
  var VIDEO_EXT = ["mp4", "webm", "mov", "m4v"];
  var COMPRESS_MAX_SIDE = 1280;
  var COMPRESS_QUALITY = 0.6;

  var uploading = false;

  function extOf(name) {
    var i = name.lastIndexOf(".");
    return i === -1 ? "" : name.slice(i + 1).toLowerCase();
  }

  function kindOf(name) {
    var ext = extOf(name);
    if (PHOTO_EXT.indexOf(ext) !== -1) return "photo";
    if (VIDEO_EXT.indexOf(ext) !== -1) return "video";
    return null;
  }

  function humanSize(bytes) {
    if (bytes >= 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + " MB";
    return Math.max(1, Math.round(bytes / 1024)) + " KB";
  }

  function onSlowConnection() {
    var c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    if (!c) return false;
    return c.saveData === true || ["slow-2g", "2g", "3g"].indexOf(c.effectiveType) !== -1;
  }

  function showError(message) {
    var bar = document.getElementById("client-error");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "client-error";
      bar.className = "error-bar";
      bar.setAttribute("role", "alert");
      bar.style.marginBottom = "12px";
      form.insertBefore(bar, form.firstChild);
    }
    bar.textContent = message;
    bar.hidden = false;
  }

  function clearError() {
    var bar = document.getElementById("client-error");
    if (bar) bar.hidden = true;
  }

  function validate(files) {
    var photos = 0;
    var videos = 0;
    for (var i = 0; i < files.length; i++) {
      var kind = kindOf(files[i].name);
      if (!kind) return "That file type is not allowed. Use JPG, PNG or WEBP photos, or an MP4, WEBM or MOV video.";
      if (kind === "photo") {
        photos++;
        if (files[i].size > MAX_PHOTO_BYTES) return files[i].name + " is larger than 10 MB.";
      } else {
        videos++;
        if (files[i].size > MAX_VIDEO_BYTES) return files[i].name + " is larger than 25 MB. Trim the video and try again.";
      }
    }
    if (videos > 1) return "Only 1 video per report.";
    if (videos && photos) return "Attach photos or one video, not both.";
    if (photos > MAX_PHOTOS) return "Up to 3 photos per report.";
    return null;
  }

  function renderThumbs() {
    thumbRow.innerHTML = "";
    var files = input.files;
    for (var i = 0; i < files.length; i++) {
      var chip = document.createElement("div");
      chip.className = "thumb-chip";
      if (kindOf(files[i].name) === "photo") {
        var img = document.createElement("img");
        img.src = URL.createObjectURL(files[i]);
        img.onload = function (url) {
          return function () { URL.revokeObjectURL(url); };
        }(img.src);
        chip.appendChild(img);
      } else {
        var tag = document.createElement("span");
        tag.className = "thumb-video-tag";
        tag.textContent = "VIDEO";
        chip.appendChild(tag);
      }
      var name = document.createElement("span");
      name.className = "thumb-name";
      name.textContent = files[i].name + " · " + humanSize(files[i].size);
      chip.appendChild(name);
      thumbRow.appendChild(chip);
    }

    if (!files.length) {
      summary.textContent = "No files chosen yet.";
      return;
    }
    var text = files.length + " file" + (files.length === 1 ? "" : "s") + " chosen.";
    if (onSlowConnection()) text += " Slow connection detected, photos will be compressed before upload.";
    summary.textContent = text;
  }

  function compressImage(file) {
    return new Promise(function (resolve) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        var scale = Math.min(1, COMPRESS_MAX_SIDE / Math.max(img.width, img.height));
        var canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(img.width * scale));
        canvas.height = Math.max(1, Math.round(img.height * scale));
        canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
        URL.revokeObjectURL(url);
        canvas.toBlob(function (blob) {
          if (!blob || blob.size >= file.size) {
            resolve({ file: file, compressed: false });
            return;
          }
          var base = file.name.slice(0, file.name.lastIndexOf(".")) || file.name;
          resolve({ file: new File([blob], base + ".jpg", { type: "image/jpeg" }), compressed: true });
        }, "image/jpeg", COMPRESS_QUALITY);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        resolve({ file: file, compressed: false });
      };
      img.src = url;
    });
  }

  function prepareFiles(files) {
    if (!onSlowConnection()) {
      return Promise.resolve(files.map(function (f) { return { file: f, compressed: false }; }));
    }
    return Promise.all(files.map(function (f) {
      return kindOf(f.name) === "photo" ? compressImage(f) : Promise.resolve({ file: f, compressed: false });
    }));
  }

  function setProgress(percent, label) {
    progressBox.hidden = false;
    progressFill.style.width = percent + "%";
    progressText.textContent = label + " " + percent + "%";
  }

  function upload(items) {
    var data = new FormData(form);
    data.delete("media");
    items.forEach(function (item) {
      data.append("media", item.file, item.file.name);
      if (item.compressed) data.append("compressed_names", item.file.name);
    });

    var xhr = new XMLHttpRequest();
    xhr.open("POST", form.action);
    xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");

    xhr.upload.onprogress = function (e) {
      if (e.lengthComputable) setProgress(Math.round((e.loaded / e.total) * 100), "Uploading…");
    };
    xhr.onload = function () {
      var body = {};
      try { body = JSON.parse(xhr.responseText); } catch (err) {}
      if (xhr.status >= 200 && xhr.status < 300 && body.ok) {
        setProgress(100, "Uploaded.");
        window.location = body.redirect;
        return;
      }
      uploading = false;
      uploadBtn.disabled = false;
      progressBox.hidden = true;
      showError(body.error || "The upload failed. Please try again.");
    };
    xhr.onerror = function () {
      uploading = false;
      uploadBtn.disabled = false;
      progressBox.hidden = true;
      showError("Lost connection to the server. Please try again.");
    };

    xhr.send(data);
  }

  input.addEventListener("change", function () {
    clearError();
    renderThumbs();
  });

  form.addEventListener("submit", function (e) {
    if (uploading) {
      e.preventDefault();
      return;
    }
    var files = Array.prototype.slice.call(input.files);
    if (!files.length) return;

    var error = validate(files);
    if (error) {
      e.preventDefault();
      showError(error);
      return;
    }

    e.preventDefault();
    clearError();
    uploading = true;
    uploadBtn.disabled = true;
    setProgress(0, onSlowConnection() ? "Compressing photos…" : "Uploading…");

    prepareFiles(files).then(function (items) {
      setProgress(0, "Uploading…");
      upload(items);
    });
  });
})();
