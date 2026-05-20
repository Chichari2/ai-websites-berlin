(function () {
  initAiSiteDemo();
  initPriceCalculator();
  initRevealAnimations();

  function initAiSiteDemo() {
    const root = document.querySelector("[data-ai-site-demo]");
    const dataEl = document.getElementById("ai-site-demo-data");
    if (!root || !dataEl) return;

    let data = {};
    try {
      data = JSON.parse(dataEl.textContent || "{}");
    } catch (_) {
      data = {};
    }

    const form = root.querySelector(".ai-site-demo__form");
    const loading = root.querySelector(".ai-site-demo__loading");
    const preview = root.querySelector(".ai-site-demo__preview");
    const titleEl = root.querySelector("[data-preview-title]");
    const headlineEl = root.querySelector("[data-preview-headline]");
    const copyEl = root.querySelector("[data-preview-copy]");
    const primaryCtaEl = root.querySelector("[data-preview-primary-cta]");
    const secondaryCtaEl = root.querySelector("[data-preview-secondary-cta]");
    const statsEl = root.querySelector("[data-preview-stats]");
    const featuresEl = root.querySelector("[data-preview-features]");
    const telegramLink = root.querySelector("[data-demo-telegram]");
    const telegramBase = (root.dataset.telegram || "").trim();
    const state = { branch: "", style: "", goal: "" };
    let typingTimer = 0;
    let loadingTimer = 0;

    if (!form || !preview || !titleEl || !headlineEl || !copyEl) return;

    applySelection(false);

    form.addEventListener("change", () => applySelection(false));
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      applySelection(true);
    });

    if (telegramLink) {
      telegramLink.addEventListener("click", (event) => {
        const href = telegramUrl();
        if (!href) return;
        event.currentTarget.href = href;
      });
    }

    function applySelection(withLoading) {
      const formData = new FormData(form);
      state.branch = String(formData.get("branch") || data.branches?.[0]?.key || "");
      state.style = String(formData.get("style") || data.styles?.[0]?.key || "");
      state.goal = String(formData.get("goal") || data.goals?.[0]?.key || "");

      clearTimeout(loadingTimer);
      if (withLoading) {
        loading.hidden = false;
        preview.classList.add("ai-site-demo__preview--muted");
        loadingTimer = setTimeout(renderPreview, 1150);
        return;
      }

      renderPreview();
    }

    function renderPreview() {
      const branch = branchData();
      const style = styleData();
      const goal = goalData();
      loading.hidden = true;
      preview.classList.remove("ai-site-demo__preview--muted");
      preview.className = "ai-site-demo__preview";
      preview.classList.add("ai-site-demo__preview--" + (state.style || "modern"));
      if (style.accent) preview.style.setProperty("--preview-accent", style.accent);
      headlineEl.textContent = branch.headline || "";
      copyEl.textContent = goal.copy || branch.copy || "";
      if (primaryCtaEl) primaryCtaEl.textContent = goal.primary_cta || data.preview_buttons?.booking || "";
      if (secondaryCtaEl) secondaryCtaEl.textContent = goal.secondary_cta || data.preview_buttons?.receptionist || "";
      renderStats(branch, goal);
      renderFeatures(branch, goal, style);
      typeText(titleEl, styledTitle(branch, style));
      updateTelegramHref();
    }

    function branchData() {
      return (data.branches || []).find((item) => item.key === state.branch) || data.branches?.[0] || {};
    }

    function styleData() {
      return (data.styles || []).find((item) => item.key === state.style) || data.styles?.[0] || {};
    }

    function goalData() {
      return (data.goals || []).find((item) => item.key === state.goal) || data.goals?.[0] || {};
    }

    function styledTitle(branch, style) {
      const business = branch.business || branch.label || "";
      if (!style.title_prefix) return business;
      return `${style.title_prefix} ${business}`;
    }

    function renderStats(branch, goal) {
      if (!statsEl) return;
      const stats = goal.stats || branch.stats || data.default_stats || [];
      statsEl.innerHTML = "";
      stats.forEach((item) => {
        const card = document.createElement("div");
        const value = document.createElement("strong");
        const label = document.createElement("span");
        value.textContent = item.value || "";
        label.textContent = item.label || "";
        card.append(value, label);
        statsEl.appendChild(card);
      });
    }

    function renderFeatures(branch, goal, style) {
      if (!featuresEl) return;
      const features = [
        ...(branch.features || []),
        ...(goal.features || []),
        ...(style.features || []),
      ].slice(0, 6);
      featuresEl.innerHTML = "";
      features.forEach((text) => {
        const card = document.createElement("div");
        card.textContent = text;
        featuresEl.appendChild(card);
      });
    }

    function labelFor(collection, key) {
      return (data[collection] || []).find((item) => item.key === key)?.label || key;
    }

    function typeText(target, text) {
      clearInterval(typingTimer);
      target.textContent = "";
      let index = 0;
      typingTimer = setInterval(() => {
        target.textContent = text.slice(0, index + 1);
        index += 1;
        if (index >= text.length) clearInterval(typingTimer);
      }, 24);
    }

    function updateTelegramHref() {
      if (!telegramLink) return;
      telegramLink.href = telegramUrl() || "#";
    }

    function telegramUrl() {
      if (!telegramBase) return "";
      const message = [
        data.telegram_intro || "Hallo! Ich interessiere mich für eine AI-Website.",
        "",
        `${data.fields?.branch || "Branche"}: ${labelFor("branches", state.branch)}`,
        `${data.fields?.style || "Stil"}: ${labelFor("styles", state.style)}`,
        `${data.fields?.goal || "Ziel"}: ${labelFor("goals", state.goal)}`,
        "",
        data.telegram_outro || "Bitte kontaktieren Sie mich.",
      ].join("\n");
      return withTelegramText(telegramBase, message);
    }
  }

  function initPriceCalculator() {
    const root = document.querySelector("[data-price-calculator]");
    const dataEl = document.getElementById("price-calculator-data");
    if (!root || !dataEl) return;

    let data = {};
    try {
      data = JSON.parse(dataEl.textContent || "{}");
    } catch (_) {
      data = {};
    }

    const checks = [...root.querySelectorAll("input[type='checkbox'][data-price]")];
    const output = root.querySelector("[data-price-output]");
    const telegramLink = root.querySelector("[data-price-telegram]");
    const telegramBase = (root.querySelector(".price-calculator__shell")?.dataset.telegram || "").trim();
    if (!checks.length || !output) return;

    checks.forEach((checkbox) => checkbox.addEventListener("change", update));
    if (telegramLink) {
      telegramLink.addEventListener("click", (event) => {
        const href = telegramUrl();
        if (!href) return;
        event.currentTarget.href = href;
      });
    }
    update();

    function selected() {
      return checks
        .filter((checkbox) => checkbox.checked)
        .map((checkbox) => ({
          label: checkbox.closest("label")?.querySelector("span")?.textContent.trim() || checkbox.value,
          price: Number(checkbox.dataset.price || "0"),
        }));
    }

    function update() {
      const total = selected().reduce((sum, item) => sum + item.price, 0);
      output.textContent = `${total.toLocaleString("de-DE")} €`;
      if (telegramLink) telegramLink.href = telegramUrl() || "#";
    }

    function telegramUrl() {
      if (!telegramBase) return "";
      const modules = selected();
      const total = modules.reduce((sum, item) => sum + item.price, 0);
      const message = [
        data.telegram_intro || "Hallo! Ich möchte ein AI-Website-Projekt anfragen.",
        "",
        `${data.telegram_modules || "Module"}: ${modules.map((item) => item.label).join(", ") || "-"}`,
        `${data.telegram_price || "Preis"}: ${total.toLocaleString("de-DE")} €`,
      ].join("\n");
      return withTelegramText(telegramBase, message);
    }
  }

  function initRevealAnimations() {
    const items = [...document.querySelectorAll(".reveal-on-scroll, .card, .pricing-card, .process-card")];
    if (!items.length) return;

    if (!("IntersectionObserver" in window)) {
      items.forEach((item) => item.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        });
      },
      { threshold: 0.14 }
    );

    items.forEach((item) => observer.observe(item));
  }

  function withTelegramText(base, text) {
    const sep = base.includes("?") ? "&" : "?";
    return base + sep + "text=" + encodeURIComponent(text);
  }
})();
