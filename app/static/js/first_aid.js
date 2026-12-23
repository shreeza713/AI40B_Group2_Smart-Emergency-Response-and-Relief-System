// Progressive enhancement for Step-by-Step First-Aid Guidance navigation (US 8.2)
document.addEventListener("DOMContentLoaded", () => {
  const wizard = document.querySelector("[data-first-aid-wizard]");
  if (!wizard) return;

  const totalSteps = Number(wizard.dataset.totalSteps || 0);
  if (!totalSteps) return;

  let activeStep = Number(wizard.dataset.currentStep || 1);

  const progressEl = wizard.querySelector("[data-step-progress]");
  const fillEl = wizard.querySelector("[data-progress-fill]");
  const prevBtn = wizard.querySelector("[data-step-prev]");
  const nextBtn = wizard.querySelector("[data-step-next]");
  const stepPanels = Array.from(wizard.querySelectorAll("[data-step-panel]"));
  const stepPills = Array.from(wizard.querySelectorAll("[data-step-jump]"));
  const listItems = Array.from(document.querySelectorAll("[data-step-list-item]"));

  const getLang = () =>
    document.documentElement.lang === "ne" ? "ne" : "en";

  const updateProgressText = () => {
    if (!progressEl) return;
    const tpl =
      getLang() === "ne"
        ? progressEl.dataset.progressTemplateNe || "चरण {current} / {total}"
        : progressEl.dataset.progressTemplateEn || "Step {current} of {total}";
    progressEl.textContent = tpl
      .replace("{current}", String(activeStep))
      .replace("{total}", String(totalSteps));
  };

  const renderStep = (targetStep, pushUrl = true) => {
    activeStep = Math.max(1, Math.min(targetStep, totalSteps));
    wizard.dataset.currentStep = String(activeStep);

    stepPanels.forEach((panel) => {
      const num = Number(panel.dataset.stepPanel);
      const isCurrent = num === activeStep;
      panel.hidden = !isCurrent;
      panel.classList.toggle("is-hidden", !isCurrent);
    });

    stepPills.forEach((pill) => {
      const num = Number(pill.dataset.stepJump);
      pill.classList.toggle("is-active", num === activeStep);
      pill.classList.toggle("is-complete", num < activeStep);
      if (num === activeStep) {
        pill.setAttribute("aria-current", "step");
      } else {
        pill.removeAttribute("aria-current");
      }
    });

    listItems.forEach((li) => {
      const num = Number(li.dataset.stepListItem);
      li.classList.toggle("is-active", num === activeStep);
    });

    if (fillEl) {
      const pct = Math.ceil((activeStep / totalSteps) * 100);
      fillEl.style.width = `${pct}%`;
    }

    if (prevBtn) {
      const base = prevBtn.dataset.baseUrl || window.location.pathname;
      const prevNum = activeStep > 1 ? activeStep - 1 : 1;
      prevBtn.setAttribute("href", `${base}?step=${prevNum}`);
      const disabled = activeStep <= 1;
      prevBtn.classList.toggle("is-disabled", disabled);
      if (disabled) {
        prevBtn.setAttribute("aria-disabled", "true");
      } else {
        prevBtn.removeAttribute("aria-disabled");
      }
    }

    if (nextBtn) {
      const base = nextBtn.dataset.baseUrl || window.location.pathname;
      const nextNum = activeStep < totalSteps ? activeStep + 1 : totalSteps;
      nextBtn.setAttribute("href", `${base}?step=${nextNum}`);
      const disabled = activeStep >= totalSteps;
      nextBtn.classList.toggle("is-disabled", disabled);
      if (disabled) {
        nextBtn.setAttribute("aria-disabled", "true");
      } else {
        nextBtn.removeAttribute("aria-disabled");
      }
    }

    updateProgressText();

    if (pushUrl && window.history && typeof window.history.replaceState === "function") {
      const url = new URL(window.location.href);
      url.searchParams.set("step", String(activeStep));
      window.history.replaceState({}, "", url.toString());
    }
  };

  if (prevBtn) {
    prevBtn.addEventListener("click", (event) => {
      event.preventDefault();
      if (activeStep > 1) {
        renderStep(activeStep - 1);
      }
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", (event) => {
      event.preventDefault();
      if (activeStep < totalSteps) {
        renderStep(activeStep + 1);
      }
    });
  }

  stepPills.forEach((pill) => {
    pill.addEventListener("click", (event) => {
      const num = Number(pill.dataset.stepJump);
      if (!Number.isNaN(num) && num >= 1 && num <= totalSteps) {
        event.preventDefault();
        renderStep(num);
      }
    });
  });

  document.addEventListener("responza:langchange", updateProgressText);
});
