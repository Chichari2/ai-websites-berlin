(function () {
  const mount = document.getElementById("ai-chat-mount");
  const labelsEl = document.getElementById("ai-chat-labels");
  if (!mount || !labelsEl) return;

  let labels = {};
  try {
    labels = JSON.parse(labelsEl.textContent || "{}");
  } catch (_) {
    labels = {};
  }

  const telegramBase = (mount.dataset.telegram || "").trim();
  const state = { open: false, messages: [], formOpen: false };
  let typingSeq = 0;

  const root = document.createElement("div");
  root.className = "ai-chat-widget";
  root.innerHTML = `
    <button type="button" class="ai-chat-launcher" aria-expanded="false" aria-controls="ai-chat-panel">
      <span aria-hidden="true">AI</span>
    </button>
    <section class="ai-chat-panel" id="ai-chat-panel" hidden aria-label="${escapeHtml(labels.title || "AI Receptionist")}">
      <header class="ai-chat-head">
        <div class="ai-chat-avatar" aria-hidden="true">AI</div>
        <div class="ai-chat-head-text">
          <div class="ai-chat-kicker">${escapeHtml(labels.badge || "Live Demo")}</div>
          <h2 class="ai-chat-title">${escapeHtml(labels.title || "AI Receptionist")}</h2>
          <p class="ai-chat-sub">${escapeHtml(labels.subtitle || "")}</p>
        </div>
        <button type="button" class="ai-chat-close" aria-label="${escapeHtml(labels.close || "Close")}" title="${escapeHtml(labels.close || "Close")}">×</button>
      </header>

      <div class="ai-chat-body">
        <div class="ai-chat-log" aria-live="polite"></div>
        <div class="ai-chat-quick" role="group" aria-label="${escapeHtml(labels.quick_label || "Quick questions")}"></div>
        <div class="ai-chat-request" hidden>
          <form class="ai-chat-request-form">
            <label>
              <span>${escapeHtml(labels.form_name || "Name")}</span>
              <input name="name" autocomplete="name" required>
            </label>
            <label>
              <span>${escapeHtml(labels.form_business || "Company / industry")}</span>
              <input name="business" autocomplete="organization">
            </label>
            <label>
              <span>${escapeHtml(labels.form_contact || "Phone or email")}</span>
              <input name="contact" autocomplete="email" required>
            </label>
            <label>
              <span>${escapeHtml(labels.form_message || "Message")}</span>
              <textarea name="message" rows="3"></textarea>
            </label>
            <button type="submit">${escapeHtml(labels.form_submit || "Send request")}</button>
          </form>
        </div>
      </div>

      <form class="ai-chat-form">
        <textarea rows="1" maxlength="1000" placeholder="${escapeHtml(labels.placeholder || "")}"></textarea>
        <button type="submit" aria-label="${escapeHtml(labels.send || "Send")}">${escapeHtml(labels.send || "Send")}</button>
      </form>
      <div class="ai-chat-actions">
        <button type="button" class="ai-chat-appointment">${escapeHtml(labels.appointment_button || "Request appointment")}</button>
      </div>
    </section>`;

  mount.replaceWith(root);

  const launcher = root.querySelector(".ai-chat-launcher");
  const panel = root.querySelector(".ai-chat-panel");
  const closeBtn = root.querySelector(".ai-chat-close");
  const log = root.querySelector(".ai-chat-log");
  const quickHost = root.querySelector(".ai-chat-quick");
  const chatForm = root.querySelector(".ai-chat-form");
  const chatInput = chatForm.querySelector("textarea");
  const appointmentBtn = root.querySelector(".ai-chat-appointment");
  const requestBox = root.querySelector(".ai-chat-request");
  const requestForm = root.querySelector(".ai-chat-request-form");

  buildQuickButtons();

  launcher.addEventListener("click", () => toggle(!state.open));
  closeBtn.addEventListener("click", () => toggle(false));
  appointmentBtn.addEventListener("click", openRequestForm);

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;
    chatInput.value = "";
    appendMessage("user", text);
    simulateAssistantReply(labels.default_reply || "", true);
  });

  requestForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const data = new FormData(requestForm);
    const payload = {
      name: String(data.get("name") || "").trim(),
      business: String(data.get("business") || "").trim(),
      contact: String(data.get("contact") || "").trim(),
      message: String(data.get("message") || "").trim(),
    };

    appendMessage("assistant", labels.form_success || "Danke! Ihre Anfrage wurde vorbereitet. Wir melden uns schnellstmöglich.");
    requestForm.reset();
    requestBox.hidden = true;
    state.formOpen = false;

    const url = telegramLinkWithText(buildRequestText(payload));
    if (url) {
      const win = window.open(url, "_blank", "noopener,noreferrer");
      if (!win) {
        setTimeout(() => {
          window.location.href = url;
        }, 700);
      }
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") toggle(false);
  });

  if (window.matchMedia("(min-width: 821px)").matches) {
    setTimeout(() => {
      if (!state.open) root.classList.add("ai-chat-widget--pulse");
    }, 6000);
  }

  function buildQuickButtons() {
    const topics = labels.quick_topics || [];
    quickHost.innerHTML = "";
    topics.forEach((topic) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "ai-chat-quick-btn";
      button.textContent = topic.title || "";
      button.addEventListener("click", () => {
        appendMessage("user", topic.title || "");
        simulateAssistantReply(topic.reply || labels.default_reply || "", true);
      });
      quickHost.appendChild(button);
    });
  }

  function toggle(open) {
    state.open = open;
    panel.hidden = !open;
    launcher.setAttribute("aria-expanded", open ? "true" : "false");
    root.classList.toggle("ai-chat-widget--open", open);
    if (open) root.classList.remove("ai-chat-widget--pulse");
    if (open) {
      ensureWelcome();
      setTimeout(() => chatInput.focus(), 60);
      scrollLog();
    }
  }

  function ensureWelcome() {
    if (state.messages.length) return;
    appendMessage("assistant", labels.welcome || "");
    appendLiveLabel();
  }

  function appendLiveLabel() {
    if (log.querySelector(".ai-chat-live-label")) return;
    const label = document.createElement("div");
    label.className = "ai-chat-live-label";
    label.textContent = labels.live_demo_label || "Live beantwortete Demo-Anfragen";
    log.appendChild(label);
  }

  function openRequestForm() {
    toggle(true);
    ensureWelcome();
    requestBox.hidden = false;
    state.formOpen = true;
    const firstInput = requestForm.querySelector("input");
    if (firstInput) firstInput.focus();
  }

  function appendMessage(role, text) {
    if (!text) return;
    state.messages.push({ role, content: text });

    const row = document.createElement("div");
    row.className = "ai-chat-row ai-chat-row--" + role;

    if (role === "assistant") {
      const mini = document.createElement("div");
      mini.className = "ai-chat-mini-avatar";
      mini.textContent = "AI";
      row.appendChild(mini);
    }

    const bubble = document.createElement("div");
    bubble.className = "ai-chat-bubble";
    bubble.textContent = text;
    row.appendChild(bubble);
    log.appendChild(row);
    scrollLog();
  }

  function simulateAssistantReply(text, showCta) {
    const id = appendTyping();
    setTimeout(() => {
      removeTyping(id);
      appendMessage("assistant", text);
      if (showCta) appendInlineCta();
    }, 650);
  }

  function appendTyping() {
    const id = "ai-chat-typing-" + ++typingSeq;
    const row = document.createElement("div");
    row.className = "ai-chat-row ai-chat-row--assistant";
    row.id = id;

    const mini = document.createElement("div");
    mini.className = "ai-chat-mini-avatar";
    mini.textContent = "AI";
    row.appendChild(mini);

    const bubble = document.createElement("div");
    bubble.className = "ai-chat-bubble ai-chat-bubble--typing";
    bubble.textContent = labels.typing || "AI schreibt...";
    row.appendChild(bubble);
    log.appendChild(row);
    scrollLog();
    return id;
  }

  function removeTyping(id) {
    const row = document.getElementById(id);
    if (row) row.remove();
  }

  function appendInlineCta() {
    if (log.querySelector(".ai-chat-inline-cta")) return;

    const row = document.createElement("div");
    row.className = "ai-chat-row ai-chat-row--assistant";

    const mini = document.createElement("div");
    mini.className = "ai-chat-mini-avatar";
    mini.textContent = "AI";
    row.appendChild(mini);

    const box = document.createElement("div");
    box.className = "ai-chat-inline-cta";

    const text = document.createElement("p");
    text.textContent = labels.inline_cta_text || "Möchten Sie so einen Assistenten für Ihr Unternehmen testen?";

    const button = document.createElement("button");
    button.type = "button";
    button.textContent = labels.inline_cta_button || labels.appointment_button || "Kostenlose Beratung anfragen";
    button.addEventListener("click", openRequestForm);

    box.append(text, button);
    row.appendChild(box);
    log.appendChild(row);
    scrollLog();
  }

  function buildRequestText(payload) {
    return [
      labels.telegram_request_header || "Neue Anfrage über AI Receptionist:",
      "",
      `Name: ${payload.name || "-"}`,
      `Branche: ${payload.business || "-"}`,
      `Kontakt: ${payload.contact || "-"}`,
      `Nachricht: ${payload.message || "-"}`,
    ].join("\n");
  }

  function telegramLinkWithText(text) {
    if (!telegramBase) return "";
    const sep = telegramBase.includes("?") ? "&" : "?";
    return telegramBase + sep + "text=" + encodeURIComponent(text.slice(0, 3300));
  }

  function scrollLog() {
    log.scrollTop = log.scrollHeight;
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
})();
