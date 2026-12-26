// Voice guidance for the core navigation message (US 5.3).

(function () {
  "use strict";

  var button = document.getElementById("route-voice");
  if (!button) return;

  if (!("speechSynthesis" in window)) {
    return;
  }

  function speak() {
    var text = button.getAttribute("data-voice-text") || "";
    if (!text) return;
    if (window.ResponZaVoice && typeof window.ResponZaVoice.speak === "function") {
      window.ResponZaVoice.speak(text);
      return;
    }
    window.speechSynthesis.cancel();
    var utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = document.documentElement.lang === "ne" ? "ne-NP" : "en-US";
    utterance.rate = 0.95;
    utterance.pitch = 1.18;
    window.speechSynthesis.speak(utterance);
  }

  button.hidden = false;
  button.addEventListener("click", speak);

  // Read the route once after the page loads, unless the user prefers no motion.
  var reduceMotion =
    document.documentElement.getAttribute("data-reduce-motion") === "true";
  if (!reduceMotion) {
    window.setTimeout(speak, 1200);
  }
})();
