// Site-wide voice navigation for blind and low-vision users (US 5.3).
// Reads the page step by step, moves focus with the voice, and works with keys.
// Alt+N next, Alt+P previous, Alt+R repeat, Alt+Enter open item,
// Alt+S start/stop, Alt+H help.

(function () {
  "use strict";

  if (window.ResponZaVoice) return;

  var STORE_KEY = "responza-voice-guide";
  var steps = [];
  var index = -1;
  var enabled = false;
  var panel = null;
  var liveRegion = null;
  var toggleButton = null;

  function isNepali() {
    return (document.documentElement.lang || "en").toLowerCase().indexOf("ne") === 0;
  }

  function text(en, ne) {
    return isNepali() ? ne : en;
  }

  function speak(message) {
    if (liveRegion) liveRegion.textContent = message;
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    var utterance = new SpeechSynthesisUtterance(message);
    utterance.lang = isNepali() ? "ne-NP" : "en-US";
    utterance.rate = 0.95;
    window.speechSynthesis.speak(utterance);
  }

  function stopSpeech() {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  function isVisible(element) {
    if (!element || element.hidden) return false;
    if (element.closest("[hidden]")) return false;
    var style = window.getComputedStyle(element);
    if (style.display === "none" || style.visibility === "hidden") return false;
    var rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function elementLabel(element) {
    var label =
      element.getAttribute("aria-label") ||
      element.getAttribute("title") ||
      "";
    if (!label && element.id) {
      var labelEl = document.querySelector('label[for="' + element.id + '"]');
      if (labelEl) label = labelEl.textContent;
    }
    if (!label) label = element.textContent || "";
    if (!label && (element.tagName === "INPUT" || element.tagName === "TEXTAREA")) {
      label = element.getAttribute("placeholder") || element.getAttribute("name") || "";
    }
    return label.replace(/\s+/g, " ").trim().slice(0, 120);
  }

  function elementKind(element, prefix) {
    var tag = element.tagName.toLowerCase();
    if (prefix === "nav") return text("Menu link", "मेनु लिंक");
    if (tag === "a") return text("Link", "लिंक");
    if (tag === "button" || element.getAttribute("role") === "button") {
      return text("Button", "बटन");
    }
    if (tag === "input" || tag === "select" || tag === "textarea") {
      return text("Field", "फाँट");
    }
    if (/^h[1-6]$/.test(tag)) return text("Heading", "शीर्षक");
    return text("Item", "वस्तु");
  }

  function collectSteps() {
    var found = [];

    var main = document.querySelector("main") || document.body;
    var mainHeading = main.querySelector("h1");
    if (mainHeading && elementLabel(mainHeading)) {
      found.push({
        el: mainHeading,
        label: elementLabel(mainHeading),
        kind: elementKind(mainHeading),
      });
    }

    var nodes = main.querySelectorAll(
      'a[href], button, input, select, textarea, [role="button"]'
    );
    nodes.forEach(function (element) {
      if (element.closest(".vnav")) return;
      if (element.type === "hidden") return;
      if (!isVisible(element)) return;
      var label = elementLabel(element);
      if (!label) return;
      found.push({ el: element, label: label, kind: elementKind(element) });
    });

    // The sidebar menu comes after the page content.
    var menuLinks = document.querySelectorAll("aside a[href]");
    menuLinks.forEach(function (element) {
      if (!isVisible(element)) return;
      var label = elementLabel(element);
      if (!label) return;
      if (found.some(function (step) { return step.el === element; })) return;
      found.push({ el: element, label: label, kind: elementKind(element, "nav") });
    });

    return found;
  }

  function pageTitle() {
    var heading = document.querySelector("main h1") || document.querySelector("h1");
    if (heading && elementLabel(heading)) return elementLabel(heading);
    return document.title || text("This page", "यो पृष्ठ");
  }

  function sayCurrent() {
    if (!steps.length) {
      speak(text("There is nothing to read on this page.", "यो पृष्ठमा पढ्न केही छैन।"));
      return;
    }
    if (index < 0) index = 0;
    var step = steps[index];
    try {
      if (step.el && typeof step.el.focus === "function") {
        if (step.kind !== "Heading") step.el.focus({ preventScroll: false });
      }
    } catch (_error) {
      // Ignore focus errors on odd elements.
    }
    speak(
      text("Step ", "चरण ") +
        (index + 1) +
        text(" of ", " / ") +
        steps.length +
        ". " +
        step.label +
        ". " +
        step.kind +
        ". " +
        text(
          "Press Alt N for the next step.",
          "अर्को चरणको लागि Alt N थिच्नुहोस्।"
        )
    );
  }

  function next() {
    if (!steps.length) steps = collectSteps();
    if (!steps.length) return sayCurrent();
    index = Math.min(index + 1, steps.length - 1);
    sayCurrent();
  }

  function previous() {
    if (!steps.length) steps = collectSteps();
    if (!steps.length) return sayCurrent();
    index = Math.max(index - 1, 0);
    sayCurrent();
  }

  function repeat() {
    sayCurrent();
  }

  function openCurrent() {
    if (!steps.length) return;
    var step = steps[Math.max(index, 0)];
    if (!step || !step.el) return;
    if (step.el.tagName === "A" && step.el.href) {
      speak(text("Opening ", "खोलिँदै ") + step.label);
      window.setTimeout(function () {
        window.location.href = step.el.href;
      }, 700);
      return;
    }
    if (step.el.tagName === "BUTTON" || step.el.getAttribute("role") === "button") {
      step.el.click();
      speak(text("Pressed ", "थिचियो ") + step.label);
      return;
    }
    step.el.focus();
    speak(text("Ready to type in ", "टाइप गर्न तयार ") + step.label);
  }

  function help() {
    speak(
      text(
        "Voice navigation. Alt N next step. Alt P previous step. " +
          "Alt R repeat. Alt Enter open the current item. " +
          "Alt S stop or start voice. Alt H help.",
        "आवाज नेभिगेसन। Alt N अर्को चरण। Alt P अघिल्लो चरण। " +
          "Alt R दोहोर्याउन। Alt Enter खोल्न। Alt S रोक्न वा सुरु गर्न। Alt H सहयोग।"
      )
    );
  }

  function start(announce) {
    if (!("speechSynthesis" in window)) {
      speak(text("Voice is not supported by this browser.", "यो ब्राउजरमा आवाज समर्थित छैन।"));
      return;
    }
    enabled = true;
    try { window.localStorage.setItem(STORE_KEY, "1"); } catch (_e) {}
    steps = collectSteps();
    index = -1;
    updateButtons();
    if (announce !== false) {
      speak(
        text("Voice navigation on. Page: ", "आवाज नेभिगेसन सुरु। पृष्ठ: ") +
          pageTitle() +
          ". " +
          text(
            "Press Alt N to hear the first step. Press Alt H for help.",
            "पहिलो चरण सुन्न Alt N थिच्नुहोस्। सहयोगको लागि Alt H थिच्नुहोस्।"
          )
      );
    }
  }

  function stop() {
    enabled = false;
    try { window.localStorage.setItem(STORE_KEY, "0"); } catch (_e) {}
    stopSpeech();
    updateButtons();
    if (liveRegion) liveRegion.textContent = text("Voice navigation off.", "आवाज नेभिगेसन बन्द।");
  }

  function toggle() {
    if (enabled) stop();
    else start(true);
  }

  function updateButtons() {
    if (!toggleButton) return;
    toggleButton.setAttribute("aria-pressed", enabled ? "true" : "false");
    toggleButton.textContent = enabled
      ? text("Voice guide: on", "आवाज गाइड: खुला")
      : text("Voice guide: off", "आवाज गाइड: बन्द");
    if (panel) panel.hidden = !enabled;
  }

  function injectStyles() {
    if (document.getElementById("vnav-styles")) return;
    var style = document.createElement("style");
    style.id = "vnav-styles";
    style.textContent = [
      ".vnav { position: fixed; right: 16px; bottom: 16px; z-index: 9999;",
      "  font-family: inherit; }",
      ".vnav__toggle { background: #0f766e; color: #ffffff; border: 0;",
      "  border-radius: 999px; padding: 10px 16px; font-size: 14px;",
      "  font-weight: 600; cursor: pointer; box-shadow: 0 6px 18px rgba(0,0,0,.25); }",
      ".vnav__toggle:focus { outline: 3px solid #f59e0b; outline-offset: 2px; }",
      ".vnav__panel { margin-top: 8px; background: #ffffff; color: #111827;",
      "  border: 1px solid #d1d5db; border-radius: 12px; padding: 10px;",
      "  box-shadow: 0 10px 30px rgba(0,0,0,.25); display: flex;",
      "  flex-wrap: wrap; gap: 6px; max-width: 320px; }",
      ".vnav__panel[hidden] { display: none; }",
      ".vnav__btn { border: 1px solid #d1d5db; background: #f9fafb;",
      "  border-radius: 8px; padding: 8px 10px; font-size: 13px; cursor: pointer; }",
      ".vnav__btn:focus { outline: 3px solid #f59e0b; outline-offset: 1px; }",
      ".vnav__status { flex-basis: 100%; font-size: 12px; color: #374151; margin: 0; }",
      ".vnav__sr { position: absolute; width: 1px; height: 1px; overflow: hidden;",
      "  clip: rect(0 0 0 0); white-space: nowrap; }",
    ].join("\n");
    document.head.appendChild(style);
  }

  function buildUi() {
    injectStyles();

    var wrap = document.createElement("div");
    wrap.className = "vnav";
    wrap.setAttribute("data-vnav", "1");

    toggleButton = document.createElement("button");
    toggleButton.type = "button";
    toggleButton.className = "vnav__toggle";
    toggleButton.setAttribute("aria-controls", "vnav-panel");
    toggleButton.addEventListener("click", toggle);

    panel = document.createElement("div");
    panel.className = "vnav__panel";
    panel.id = "vnav-panel";
    panel.setAttribute("role", "group");
    panel.setAttribute("aria-label", text("Voice navigation controls", "आवाज नेभिगेसन नियन्त्रण"));
    panel.hidden = true;

    function addButton(labelEn, labelNe, handler) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "vnav__btn";
      button.textContent = text(labelEn, labelNe);
      button.addEventListener("click", handler);
      panel.appendChild(button);
      return button;
    }

    addButton("Next", "अर्को", next);
    addButton("Previous", "अघिल्लो", previous);
    addButton("Repeat", "दोहोर्याउनु", repeat);
    addButton("Open", "खोल्नु", openCurrent);
    addButton("Help", "सहयोग", help);
    addButton("Stop", "रोक्नु", stop);

    var status = document.createElement("p");
    status.className = "vnav__status";
    status.textContent = text(
      "Alt N next, Alt P previous, Alt R repeat, Alt Enter open, Alt S start/stop, Alt H help.",
      "Alt N अर्को, Alt P अघिल्लो, Alt R दोहोर्याउन, Alt Enter खोल्न, Alt S सुरु/रोक्न, Alt H सहयोग।"
    );
    panel.appendChild(status);

    liveRegion = document.createElement("p");
    liveRegion.className = "vnav__sr";
    liveRegion.setAttribute("role", "status");
    liveRegion.setAttribute("aria-live", "polite");
    liveRegion.setAttribute("aria-atomic", "true");

    wrap.appendChild(toggleButton);
    wrap.appendChild(panel);
    document.body.appendChild(wrap);
    document.body.appendChild(liveRegion);

    // The panel stays hidden until voice guidance is turned on, so it never covers page content.
    panel.hidden = true;
    updateButtons();
  }

  function handleKeys(event) {
    if (!event.altKey || event.ctrlKey || event.metaKey) return;
    var key = (event.key || "").toLowerCase();
    if (key === "n") { event.preventDefault(); if (!enabled) start(false); next(); }
    else if (key === "p") { event.preventDefault(); if (!enabled) start(false); previous(); }
    else if (key === "r") { event.preventDefault(); if (!enabled) start(false); repeat(); }
    else if (key === "enter") { event.preventDefault(); if (!enabled) start(false); openCurrent(); }
    else if (key === "s") { event.preventDefault(); toggle(); }
    else if (key === "h") { event.preventDefault(); help(); }
  }

  function init() {
    buildUi();
    document.addEventListener("keydown", handleKeys, true);

    var saved = "0";
    try { saved = window.localStorage.getItem(STORE_KEY) || "0"; } catch (_e) {}
    var wanted = saved === "1";
    var checkbox = document.getElementById("voice_guidance");
    if (checkbox && checkbox.checked) wanted = true;

    if (wanted) {
      enabled = true;
      steps = collectSteps();
      index = -1;
      updateButtons();
      window.setTimeout(function () {
        speak(
          text("Voice navigation on. Page: ", "आवाज नेभिगेसन सुरु। पृष्ठ: ") +
            pageTitle() +
            ". " +
            text(
              "Press Alt N to hear the first step. Press Alt H for help.",
              "पहिलो चरण सुन्न Alt N थिच्नुहोस्। सहयोगको लागि Alt H थिच्नुहोस्।"
            )
        );
      }, 600);
    }
  }

  window.ResponZaVoice = {
    start: function () { start(true); },
    stop: stop,
    toggle: toggle,
    next: next,
    previous: previous,
    repeat: repeat,
    open: openCurrent,
    help: help,
    setEnabled: function (value) {
      if (value) { enabled = true; updateButtons(); }
      else { stop(); }
    },
    isEnabled: function () { return enabled; },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
