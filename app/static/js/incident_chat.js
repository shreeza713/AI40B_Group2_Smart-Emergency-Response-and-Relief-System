  // Incident chat extras: quick replies, typing indicator, location sharing (US 5.1).

(function () {
  "use strict";

  var section = document.getElementById("chat");
  if (!section) return;

  var incidentId = section.getAttribute("data-incident-id");
  var unit = section.getAttribute("data-unit");
  var threadUrl = section.getAttribute("data-thread-url");
  var sendUrl = section.getAttribute("data-send-url");
  var typingUrl = section.getAttribute("data-typing-url");
  if (!incidentId || !unit || !sendUrl) return;

  var tokenInput = section.querySelector('input[name="csrf_token"]');
  var token = tokenInput ? tokenInput.value : "";

  var textarea = document.getElementById("chat-message");
  var quickBox = document.getElementById("chat-quick-replies");
  var typingNotice = document.getElementById("chat-typing");
  var shareButton = document.getElementById("chat-share-location");
  var shareStatus = document.getElementById("chat-share-status");

  function postJson(url, payload) {
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": token,
        Accept: "application/json",
      },
      credentials: "same-origin",
      body: JSON.stringify(payload),
    });
  }

  // Quick replies.
  if (quickBox && textarea) {
    quickBox.hidden = false;
    quickBox.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-quick-reply]");
      if (!button) return;
      textarea.value = button.getAttribute("data-quick-reply");
      textarea.focus();
    });
  }

  // Typing indicator: tell the other side, then show theirs.
  var lastTypingSent = 0;
  function tellTyping() {
    var now = Date.now();
    if (now - lastTypingSent < 3000) return;
    lastTypingSent = now;
    postJson(typingUrl, { unit: unit, sender_type: "victim", is_typing: true })
      .catch(function () {});
  }

  if (textarea) {
    textarea.addEventListener("input", tellTyping);
  }

  function pollTyping() {
    if (!typingUrl || !threadUrl) return;
    fetch(
      threadUrl +
        "?unit=" +
        encodeURIComponent(unit) +
        "&viewer=victim",
      { headers: { Accept: "application/json" }, credentials: "same-origin" }
    )
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        if (!typingNotice || !data) return;
        typingNotice.hidden = !data.is_typing;
      })
      .catch(function () {});
  }

  if (typingNotice && threadUrl) {
    window.setInterval(pollTyping, 6000);
  }

  // Share the current location in the chat thread.
  if (shareButton) {
    shareButton.hidden = false;
    shareButton.addEventListener("click", function () {
      if (shareStatus) shareStatus.textContent = "Getting your location…";
      if (!navigator.geolocation) {
        if (shareStatus) shareStatus.textContent = "This browser cannot share location.";
        return;
      }
      navigator.geolocation.getCurrentPosition(
        function (position) {
          postJson(sendUrl, {
            unit: unit,
            sender_type: "victim",
            message_type: "location",
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
          })
            .then(function (response) {
              if (!response.ok) throw new Error("send failed");
              if (shareStatus) shareStatus.textContent = "Location shared.";
              window.location.reload();
            })
            .catch(function () {
              if (shareStatus) shareStatus.textContent = "Could not share your location.";
            });
        },
        function () {
          if (shareStatus) shareStatus.textContent = "Location permission was denied.";
        },
        { enableHighAccuracy: true, timeout: 10000 }
      );
    });
  }
})();
