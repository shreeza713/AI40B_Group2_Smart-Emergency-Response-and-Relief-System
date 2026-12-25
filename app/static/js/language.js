// Accessible English / Nepali language selector and live bilingual UI updater for RespONZa
document.addEventListener("DOMContentLoaded", () => {
  const switchers = document.querySelectorAll("[data-lang-switcher]");
  if (!switchers.length) return;

  const STORAGE_KEY = "responza_preferred_lang";

  const applyTranslationsToPage = (lang) => {
    const safeLang = lang === "ne" ? "ne" : "en";
    document.documentElement.lang = safeLang;

    document.querySelectorAll("[data-i18n-en][data-i18n-ne]").forEach((el) => {
      const nextText = safeLang === "ne" ? el.dataset.i18nNe : el.dataset.i18nEn;
      if (typeof nextText === "string" && nextText.length > 0) {
        el.textContent = nextText;
      }
    });

    document.querySelectorAll("[data-i18n-aria-en][data-i18n-aria-ne]").forEach((el) => {
      const nextAria = safeLang === "ne" ? el.dataset.i18nAriaNe : el.dataset.i18nAriaEn;
      if (typeof nextAria === "string" && nextAria.length > 0) {
        el.setAttribute("aria-label", nextAria);
      }
    });

    document.querySelectorAll("[data-i18n-title-en][data-i18n-title-ne]").forEach((el) => {
      const nextTitle = safeLang === "ne" ? el.dataset.i18nTitleNe : el.dataset.i18nTitleEn;
      if (typeof nextTitle === "string" && nextTitle.length > 0) {
        el.textContent = nextTitle;
      }
    });

    document.querySelectorAll("[data-i18n-placeholder-en][data-i18n-placeholder-ne]").forEach((el) => {
      const nextPlaceholder = safeLang === "ne" ? el.dataset.i18nPlaceholderNe : el.dataset.i18nPlaceholderEn;
      if (typeof nextPlaceholder === "string" && nextPlaceholder.length > 0) {
        el.setAttribute("placeholder", nextPlaceholder);
      }
    });

    document.dispatchEvent(
      new CustomEvent("responza:langchange", { detail: { lang: safeLang } })
    );
  };

  const applySelectionToSwitcher = (switcher, lang) => {
    const toggle = switcher.querySelector(".lang-switcher__toggle");
    const codeEl = switcher.querySelector("[data-lang-code]");
    const labelEl = switcher.querySelector("[data-lang-label]");
    const options = switcher.querySelectorAll("[data-lang-option]");

    let matchedOption = null;
    options.forEach((opt) => {
      const isSelected = opt.dataset.langOption === lang;
      opt.classList.toggle("is-selected", isSelected);
      opt.setAttribute("aria-selected", String(isSelected));
      if (isSelected) {
        matchedOption = opt;
      }
    });

    if (matchedOption) {
      if (codeEl) codeEl.textContent = matchedOption.dataset.langCodeText || lang.toUpperCase();
      if (labelEl) labelEl.textContent = matchedOption.dataset.langLabelText || lang;
      if (toggle) {
        const nextAria =
          lang === "ne"
            ? "भाषा छान्नुहोस् (हाल: नेपाली)"
            : "Select language (Current: English)";
        toggle.setAttribute("aria-label", nextAria);
      }
      switcher.dataset.currentLang = lang;
    }
  };

  const persistServerLanguage = (switcher, lang) => {
    const endpoint = switcher.dataset.langEndpoint;
    if (!endpoint || typeof window.fetch !== "function") {
      return Promise.resolve(false);
    }
    const headers = {
      "Content-Type": "application/json",
      "X-Requested-With": "XMLHttpRequest",
    };
    if (switcher.dataset.csrfToken) {
      headers["X-CSRFToken"] = switcher.dataset.csrfToken;
    }
    return window
      .fetch(endpoint, {
        method: "POST",
        headers,
        body: JSON.stringify({ lang }),
        credentials: "same-origin",
      })
      .then((response) => response.ok)
      .catch(() => false);
  };

  const closeMenu = (switcher, returnFocus = false) => {
    const toggle = switcher.querySelector(".lang-switcher__toggle");
    const menu = switcher.querySelector(".lang-switcher__menu");
    if (!toggle || !menu) return;
    menu.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
    if (returnFocus) toggle.focus();
  };

  const openMenu = (switcher) => {
    const toggle = switcher.querySelector(".lang-switcher__toggle");
    const menu = switcher.querySelector(".lang-switcher__menu");
    if (!toggle || !menu) return;
    menu.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    const selected =
      menu.querySelector('.lang-switcher__option[aria-selected="true"]') ||
      menu.querySelector(".lang-switcher__option");
    if (selected) selected.focus();
  };

  // Restore saved client preference if server did not specify an explicit session language
  let savedLang = null;
  try {
    savedLang = window.localStorage.getItem(STORAGE_KEY);
  } catch {
    savedLang = null;
  }

  switchers.forEach((switcher) => {
    const toggle = switcher.querySelector(".lang-switcher__toggle");
    const menu = switcher.querySelector(".lang-switcher__menu");
    const options = Array.from(switcher.querySelectorAll("[data-lang-option]"));
    if (!toggle || !menu) return;

    // The server language wins. Fall back to the saved client preference.
    const serverLang = switcher.dataset.currentLang;
    const hasServerLang = Boolean(switcher.dataset.serverLang);
    let initialLang = null;
    if (hasServerLang && (serverLang === "en" || serverLang === "ne")) {
      initialLang = serverLang;
    } else if (savedLang === "en" || savedLang === "ne") {
      initialLang = savedLang;
    }

    if (initialLang) {
      switchers.forEach((item) => applySelectionToSwitcher(item, initialLang));
      applyTranslationsToPage(initialLang);
      if (!hasServerLang && initialLang !== "en") {
        persistServerLanguage(switcher, initialLang);
      }
    }

    toggle.addEventListener("click", (event) => {
      event.stopPropagation();
      const isExpanded = toggle.getAttribute("aria-expanded") === "true";
      if (isExpanded) {
        closeMenu(switcher);
      } else {
        openMenu(switcher);
      }
    });

    toggle.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown" || event.key === "Enter" || event.key === " ") {
        if (menu.hidden) {
          event.preventDefault();
          openMenu(switcher);
        }
      }
    });

    options.forEach((option, index) => {
      option.addEventListener("click", () => {
        const chosenLang = option.dataset.langOption;
        if (!chosenLang) return;

        if (option.type === "submit") {
          try {
            window.localStorage.setItem(STORAGE_KEY, chosenLang);
          } catch {
            // Ignore storage restrictions
          }
          return;
        }

        switchers.forEach((item) => applySelectionToSwitcher(item, chosenLang));
        applyTranslationsToPage(chosenLang);
        try {
          window.localStorage.setItem(STORAGE_KEY, chosenLang);
        } catch {
          // Ignore storage restrictions
        }
        persistServerLanguage(switcher, chosenLang).then((saved) => {
          if (saved) {
            window.location.reload();
          }
        });
        closeMenu(switcher, true);
      });

      option.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown") {
          event.preventDefault();
          options[(index + 1) % options.length].focus();
        } else if (event.key === "ArrowUp") {
          event.preventDefault();
          options[(index - 1 + options.length) % options.length].focus();
        } else if (event.key === "Escape") {
          event.preventDefault();
          closeMenu(switcher, true);
        } else if (event.key === "Tab") {
          closeMenu(switcher);
        }
      });
    });
  });

  document.addEventListener("click", (event) => {
    switchers.forEach((switcher) => {
      if (!switcher.contains(event.target)) {
        closeMenu(switcher);
      }
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      switchers.forEach((switcher) => {
        const menu = switcher.querySelector(".lang-switcher__menu");
        if (menu && !menu.hidden) {
          closeMenu(switcher, true);
        }
      });
    }
  });
});
