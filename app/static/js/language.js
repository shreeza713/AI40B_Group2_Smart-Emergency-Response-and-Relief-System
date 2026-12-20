/* Language switcher: updates text, stores the choice, and tells the server. */
(function () {
  "use strict";

  var STORAGE_KEY = "responza-lang";

  function getStoredLang() {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch (e) {
      return null;
    }
  }

  function storeLang(lang) {
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch (e) {
      /* storage is optional */
    }
  }

  function applyLanguage(lang) {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n-en][data-i18n-ne]").forEach(function (el) {
      var text = lang === "ne" ? el.getAttribute("data-i18n-ne") : el.getAttribute("data-i18n-en");
      if (text !== null) {
        el.textContent = text;
      }
    });
    document.querySelectorAll("[data-lang-switcher]").forEach(function (switcher) {
      switcher.setAttribute("data-current-lang", lang);
      var code = switcher.querySelector("[data-lang-code]");
      var label = switcher.querySelector("[data-lang-label]");
      var option = switcher.querySelector('[data-lang-option="' + lang + '"]');
      if (code && option) {
        code.textContent = option.getAttribute("data-lang-code-text") || code.textContent;
      }
      if (label && option) {
        label.textContent = option.getAttribute("data-lang-label-text") || label.textContent;
      }
      switcher.querySelectorAll("[data-lang-option]").forEach(function (btn) {
        var active = btn.getAttribute("data-lang-option") === lang;
        btn.classList.toggle("is-selected", active);
        btn.setAttribute("aria-selected", active ? "true" : "false");
      });
    });
  }

  function saveLanguage(switcher, lang) {
    storeLang(lang);
    applyLanguage(lang);
    var endpoint = switcher.getAttribute("data-lang-endpoint");
    var token = switcher.getAttribute("data-csrf-token") || "";
    if (!endpoint) {
      return;
    }
    var body = new URLSearchParams();
    body.set("lang", lang);
    body.set("csrf_token", token);
    fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: body.toString(),
      credentials: "same-origin",
    }).catch(function () {
      /* keep the client-side language even if the request fails */
    });
  }

  function setupSwitcher(switcher) {
    var toggle = switcher.querySelector(".lang-switcher__toggle");
    var menu = switcher.querySelector(".lang-switcher__menu");
    if (!toggle || !menu) {
      return;
    }

    function closeMenu() {
      menu.hidden = true;
      toggle.setAttribute("aria-expanded", "false");
    }

    toggle.addEventListener("click", function () {
      var isOpen = !menu.hidden;
      menu.hidden = isOpen;
      toggle.setAttribute("aria-expanded", isOpen ? "false" : "true");
    });

    switcher.querySelectorAll("[data-lang-option]").forEach(function (option) {
      option.addEventListener("click", function () {
        var lang = option.getAttribute("data-lang-option");
        if (lang) {
          saveLanguage(switcher, lang);
        }
        closeMenu();
      });
    });

    document.addEventListener("click", function (event) {
      if (!switcher.contains(event.target)) {
        closeMenu();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        closeMenu();
      }
    });
  }

  function init() {
    var serverLang = "";
    var switcher = document.querySelector("[data-lang-switcher]");
    if (switcher) {
      serverLang = switcher.getAttribute("data-server-lang") || "";
    }
    var stored = getStoredLang();
    if (!serverLang && stored && stored !== document.documentElement.lang) {
      applyLanguage(stored);
    }
    document.querySelectorAll("[data-lang-switcher]").forEach(setupSwitcher);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
