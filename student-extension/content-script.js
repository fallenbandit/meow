(function mentorosContentScript() {
  if (window.__mentorosStudentExtensionLoaded) {
    return;
  }
  window.__mentorosStudentExtensionLoaded = true;

  const ROOT_ID = "mentoros-student-banner-root";
  const STYLE_ID = "mentoros-student-banner-style";

  function ensureStyle() {
    if (document.getElementById(STYLE_ID)) {
      return;
    }

    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      #${ROOT_ID} {
        all: initial;
        position: fixed;
        top: 16px;
        right: 16px;
        z-index: 2147483647;
        width: min(360px, calc(100vw - 32px));
        font-family: Inter, ui-sans-serif, system-ui, sans-serif;
      }
      #${ROOT_ID} .mentoros-card {
        border-radius: 18px;
        overflow: hidden;
        box-shadow: 0 22px 48px rgba(15, 23, 42, 0.28);
        border: 1px solid rgba(255, 255, 255, 0.18);
        background: linear-gradient(135deg, #eff6ff 0%, #ffffff 100%);
        color: #0f172a;
      }
      #${ROOT_ID} .mentoros-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 12px 14px;
        background: linear-gradient(135deg, #1d4ed8 0%, #0f766e 100%);
        color: white;
      }
      #${ROOT_ID} .mentoros-brand {
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }
      #${ROOT_ID} .mentoros-state {
        border-radius: 999px;
        padding: 6px 10px;
        background: rgba(255, 255, 255, 0.18);
        font-size: 12px;
        font-weight: 600;
      }
      #${ROOT_ID} .mentoros-body {
        display: grid;
        gap: 10px;
        padding: 14px;
      }
      #${ROOT_ID} .mentoros-title {
        font-size: 16px;
        font-weight: 700;
        line-height: 1.35;
      }
      #${ROOT_ID} .mentoros-subtitle,
      #${ROOT_ID} .mentoros-meta {
        font-size: 13px;
        line-height: 1.45;
        color: #334155;
      }
      #${ROOT_ID} .mentoros-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
      }
      #${ROOT_ID} .mentoros-chip {
        border-radius: 999px;
        padding: 6px 10px;
        background: #e2e8f0;
      }
    `;

    document.documentElement.appendChild(style);
  }

  function ensureRoot() {
    let root = document.getElementById(ROOT_ID);
    if (!root) {
      root = document.createElement("div");
      root.id = ROOT_ID;
      document.documentElement.appendChild(root);
    }
    return root;
  }

  function clearBanner() {
    const root = document.getElementById(ROOT_ID);
    if (root) {
      root.remove();
    }
  }

  function renderBanner(payload) {
    ensureStyle();
    const root = ensureRoot();

    root.innerHTML = `
      <div class="mentoros-card">
        <div class="mentoros-head">
          <div class="mentoros-brand">MentorOS</div>
          <div class="mentoros-state">${payload.state.replaceAll("_", " ")}</div>
        </div>
        <div class="mentoros-body">
          <div class="mentoros-title">${escapeHtml(payload.assignmentTitle)}</div>
          <div class="mentoros-subtitle">${escapeHtml(payload.assignmentSubject)}</div>
          <div class="mentoros-meta">
            <span class="mentoros-chip">tab: ${escapeHtml(payload.activeHost || "unknown")}</span>
            <span class="mentoros-chip">confidence: ${Math.round((payload.confidence ?? 0) * 100)}%</span>
          </div>
          <div class="mentoros-subtitle">${escapeHtml(payload.reason)}</div>
        </div>
      </div>
    `;
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message?.type === "mentoros:ping") {
      sendResponse({ ok: true });
      return;
    }

    if (message?.type === "mentoros:set-banner") {
      renderBanner(message.payload);
      sendResponse({ ok: true });
      return;
    }

    if (message?.type === "mentoros:clear-banner") {
      clearBanner();
      sendResponse({ ok: true });
    }
  });
})();
