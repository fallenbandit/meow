import { type ExtensionState, getState } from "@/lib/state";

const ROOT_ID = "mentoros-student-root";

function badgeLabel(state: string): string {
  const labels: Record<string, string> = {
    on_task: "On task",
    plausibly_related: "Related",
    off_task: "Off task",
    shortcut_seeking: "Shortcut seeking",
    needs_parent_approval: "Ask parent",
  };
  return labels[state] ?? "Monitoring";
}

const MODAL_ROOT_ID = "mentoros-student-modal";

function createModalRoot(): { root: HTMLDivElement; modal: HTMLDivElement } {
  const existing = document.getElementById(MODAL_ROOT_ID) as HTMLDivElement | null;
  if (existing) existing.remove();

  const host = document.createElement("div");
  host.id = MODAL_ROOT_ID;
  host.style.all = "initial";
  host.style.position = "fixed";
  host.style.inset = "0";
  host.style.zIndex = "2147483647";
  host.style.display = "none";

  const shadow = host.attachShadow({ mode: "open" });
  const style = document.createElement("style");
  style.textContent = `
    :host { all: initial; }
    .scrim {
      position: fixed;
      inset: 0;
      background: rgba(7, 11, 20, 0.82);
      backdrop-filter: blur(22px) saturate(120%);
      -webkit-backdrop-filter: blur(22px) saturate(120%);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 32px;
      animation: fade 220ms ease forwards;
    }
    @keyframes fade { from { opacity: 0; } to { opacity: 1; } }
    @keyframes lift { from { transform: translateY(18px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
    .card {
      width: 560px;
      max-width: 100%;
      border-radius: 28px;
      padding: 40px 40px 32px;
      background:
        radial-gradient(circle at 20% 0%, rgba(56, 189, 248, 0.22), transparent 55%),
        linear-gradient(180deg, rgba(10, 17, 31, 0.98), rgba(14, 24, 44, 0.98));
      border: 1px solid rgba(148, 163, 184, 0.26);
      box-shadow: 0 40px 120px rgba(2, 6, 18, 0.7);
      color: #e6eefc;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      animation: lift 240ms ease forwards;
    }
    .eyebrow {
      font-size: 11px;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      color: #7dd3fc;
    }
    .title {
      margin-top: 10px;
      font-size: 26px;
      line-height: 1.2;
      font-weight: 800;
    }
    .message {
      margin-top: 18px;
      font-size: 15px;
      line-height: 1.55;
      color: #cbd5e1;
    }
    .context {
      margin-top: 18px;
      padding: 14px 16px;
      border-radius: 16px;
      border: 1px solid rgba(148, 163, 184, 0.2);
      background: rgba(15, 23, 42, 0.55);
      font-size: 13px;
      color: #94a3b8;
    }
    .actions {
      margin-top: 26px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .btn {
      appearance: none;
      border: 0;
      border-radius: 14px;
      padding: 14px 16px;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      text-align: center;
      transition: transform 120ms ease, filter 120ms ease;
    }
    .btn:hover { transform: translateY(-1px); filter: brightness(1.08); }
    .btn.primary {
      background: linear-gradient(135deg, #38bdf8, #2563eb);
      color: #f8fbff;
    }
    .btn.secondary {
      background: rgba(30, 41, 59, 0.75);
      border: 1px solid rgba(148, 163, 184, 0.25);
      color: #e2e8f0;
    }
    .reason {
      margin-top: 14px;
      display: none;
      flex-direction: column;
      gap: 8px;
    }
    .reason.visible { display: flex; }
    textarea {
      width: 100%;
      box-sizing: border-box;
      min-height: 92px;
      border-radius: 14px;
      border: 1px solid rgba(148, 163, 184, 0.28);
      background: rgba(9, 14, 26, 0.85);
      color: #f1f5f9;
      padding: 12px 14px;
      font: inherit;
      resize: vertical;
    }
    .status {
      margin-top: 14px;
      font-size: 12px;
      color: #94a3b8;
      text-align: center;
    }
  `;

  const modal = document.createElement("div");
  modal.className = "scrim";
  shadow.append(style, modal);
  document.documentElement.append(host);
  return { root: host, modal };
}

function isHardIntervention(state: ExtensionState): boolean {
  const e = state.lastEvaluation;
  if (!e?.intervention.should_intervene) return false;
  const s = e.classification.state;
  return s === "off_task" || s === "shortcut_seeking";
}

function hasApprovalResolved(state: ExtensionState): boolean {
  const s = state.pendingApproval?.status;
  return s === "approved_once" || s === "approved_session";
}

function assignmentReturnUrl(state: ExtensionState): string | null {
  const res = state.activeSession?.assignment?.allowed_resources;
  return Array.isArray(res) && res.length > 0 ? res[0] : null;
}

function renderModal(
  host: HTMLDivElement,
  modal: HTMLDivElement,
  state: ExtensionState,
  reasonDraft: string,
  reasonOpen: boolean,
): void {
  if (!isHardIntervention(state) || hasApprovalResolved(state)) {
    host.style.display = "none";
    return;
  }
  host.style.display = "block";

  const e = state.lastEvaluation!;
  const assignment = state.activeSession?.assignment;
  const returnUrl = assignmentReturnUrl(state);
  const returnLabel = assignment?.title
    ? `Back to “${assignment.title}”`
    : "Back to your assignment";
  const pending = state.pendingApproval?.status === "pending";

  modal.innerHTML = `
    <div class="card" role="dialog" aria-modal="true">
      <div class="eyebrow">MentorOS supervision</div>
      <div class="title">${badgeLabel(e.classification.state)} — step back for a moment.</div>
      <div class="message">${e.intervention.message ?? "This page doesn't look related to your current assignment."}</div>
      ${
        assignment
          ? `<div class="context">Current session: <strong>${assignment.title}</strong>${assignment.subject ? ` • ${assignment.subject}` : ""}</div>`
          : ""
      }
      <div class="actions">
        <button class="btn primary" data-modal-action="return">${returnLabel}</button>
        <button class="btn secondary" data-modal-action="ask">${pending ? "Waiting for parent…" : "Ask a parent exception"}</button>
      </div>
      <div class="reason ${reasonOpen && !pending ? "visible" : ""}">
        <textarea id="mentoros-modal-reason" placeholder="Explain to your parent why this page helps you finish the assignment.">${reasonDraft}</textarea>
        <button class="btn primary" data-modal-action="submit-approval">Send request to parent</button>
      </div>
      ${
        pending
          ? `<div class="status">Request sent — waiting for parent approval.</div>`
          : returnUrl
            ? `<div class="status">Return URL: ${returnUrl}</div>`
            : ""
      }
    </div>
  `;
}

function createRoot(): {
  root: HTMLDivElement;
  panel: HTMLDivElement;
} {
  let host = document.getElementById(ROOT_ID) as HTMLDivElement | null;
  if (host) {
    host.remove();
  }

  host = document.createElement("div");
  host.id = ROOT_ID;
  host.style.all = "initial";
  host.style.position = "fixed";
  host.style.top = "20px";
  host.style.right = "20px";
  host.style.zIndex = "2147483647";

  const shadow = host.attachShadow({ mode: "open" });
  const style = document.createElement("style");
  style.textContent = `
    :host { all: initial; }
    .panel {
      width: 360px;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: #e5eefb;
      background:
        radial-gradient(circle at top left, rgba(59, 130, 246, 0.28), transparent 38%),
        linear-gradient(180deg, rgba(8, 15, 29, 0.96), rgba(12, 22, 39, 0.98));
      border: 1px solid rgba(148, 163, 184, 0.28);
      border-radius: 22px;
      box-shadow: 0 24px 64px rgba(15, 23, 42, 0.42);
      backdrop-filter: blur(18px);
      overflow: hidden;
    }
    .header, .body, .approval {
      padding: 18px 20px;
    }
    .header {
      border-bottom: 1px solid rgba(148, 163, 184, 0.16);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }
    .eyebrow {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      color: #7dd3fc;
    }
    .title {
      margin-top: 6px;
      font-size: 17px;
      line-height: 1.35;
      font-weight: 700;
    }
    .badge {
      border-radius: 999px;
      padding: 7px 10px;
      font-size: 12px;
      font-weight: 700;
      background: rgba(15, 23, 42, 0.72);
      border: 1px solid rgba(148, 163, 184, 0.24);
      color: #f8fafc;
      white-space: nowrap;
    }
    .meta, .message, .approval-copy, .muted {
      font-size: 13px;
      line-height: 1.5;
      color: #cbd5e1;
    }
    .message {
      margin-top: 14px;
      padding: 12px 14px;
      border-radius: 14px;
      background: rgba(14, 116, 144, 0.18);
      border: 1px solid rgba(34, 211, 238, 0.18);
    }
    .actions {
      display: flex;
      gap: 10px;
      margin-top: 16px;
    }
    .button {
      appearance: none;
      border: 0;
      border-radius: 12px;
      padding: 10px 14px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      transition: transform 120ms ease, opacity 120ms ease;
    }
    .button:hover {
      transform: translateY(-1px);
    }
    .button.primary {
      background: linear-gradient(135deg, #38bdf8, #2563eb);
      color: #eff6ff;
    }
    .button.secondary {
      background: rgba(30, 41, 59, 0.7);
      color: #e2e8f0;
      border: 1px solid rgba(148, 163, 184, 0.24);
    }
    .approval {
      border-top: 1px solid rgba(148, 163, 184, 0.16);
      display: none;
      gap: 10px;
      flex-direction: column;
      background: rgba(15, 23, 42, 0.3);
    }
    .approval.visible {
      display: flex;
    }
    textarea {
      width: 100%;
      min-height: 92px;
      resize: vertical;
      border-radius: 14px;
      border: 1px solid rgba(148, 163, 184, 0.26);
      background: rgba(15, 23, 42, 0.72);
      color: #f8fafc;
      padding: 12px 14px;
      font: inherit;
      box-sizing: border-box;
    }
    .status {
      font-size: 12px;
      color: #94a3b8;
    }
  `;

  const panel = document.createElement("div");
  panel.className = "panel";
  shadow.append(style, panel);
  document.documentElement.append(host);
  return { root: host, panel };
}

function renderPanel(
  panel: HTMLDivElement,
  state: ExtensionState,
  reasonDraft: string,
): void {
  const session = state.activeSession;
  const evaluation = state.lastEvaluation;
  const pendingApproval = state.pendingApproval;
  const assignment = session?.assignment;

  const needsApproval =
    evaluation?.intervention.requires_explicit_child_request ||
    evaluation?.intervention.trigger_parent_request ||
    pendingApproval?.status === "pending";

  panel.innerHTML = `
    <section class="header">
      <div>
        <div class="eyebrow">MentorOS Student</div>
        <div class="title">${assignment?.title ?? "Choose a session in the popup"}</div>
      </div>
      <div class="badge">${evaluation ? badgeLabel(evaluation.classification.state) : state.monitoringEnabled ? "Watching" : "Idle"}</div>
    </section>
    <section class="body">
      <div class="meta">
        ${
          session
            ? `${session.child?.name ?? "Student"} • ${assignment?.subject ?? "Assignment"}`
            : "The extension is waiting for a session selection."
        }
      </div>
      ${
        evaluation
          ? `<div class="meta" style="margin-top:10px;">Confidence ${(evaluation.classification.confidence * 100).toFixed(0)}%</div>`
          : ""
      }
      ${
        evaluation?.intervention.message
          ? `<div class="message">${evaluation.intervention.message}</div>`
          : ""
      }
      <div class="actions">
        <button class="button primary" data-action="sample">Sample now</button>
        <button class="button secondary" data-action="toggle">${state.monitoringEnabled ? "Pause" : "Resume"}</button>
      </div>
      ${
        state.lastError
          ? `<div class="status" style="margin-top: 12px; color: #fca5a5;">${state.lastError}</div>`
          : state.lastSampledAt
            ? `<div class="status" style="margin-top: 12px;">Last checked ${new Date(state.lastSampledAt).toLocaleTimeString()}</div>`
            : `<div class="status" style="margin-top: 12px;">No sample captured yet.</div>`
      }
    </section>
    <section class="approval ${needsApproval ? "visible" : ""}">
      <div class="approval-copy">
        ${
          pendingApproval?.status === "pending"
            ? "Parent approval is pending."
            : "Need to use an external helper? Explain why before asking."
        }
      </div>
      <textarea id="mentoros-approval-reason" placeholder="I need this because...">${reasonDraft}</textarea>
      <div class="actions" style="margin-top: 0;">
        <button class="button primary" data-action="approval">Ask Parent</button>
      </div>
      ${
        pendingApproval
          ? `<div class="status">Current request: ${pendingApproval.requested_target}</div>`
          : ""
      }
    </section>
  `;
}

function currentTarget(): string {
  return window.location.href;
}

export default defineContentScript({
  matches: ["http://*/*", "https://*/*"],
  main() {
    const { panel } = createRoot();
    const { root: modalHost, modal } = createModalRoot();
    let reasonDraft = "";
    let modalReasonDraft = "";
    let modalReasonOpen = false;

    const refresh = async () => {
      const state = await getState();
      renderPanel(panel, state, reasonDraft);
      renderModal(modalHost, modal, state, modalReasonDraft, modalReasonOpen);
      const panelTa = panel.querySelector<HTMLTextAreaElement>(
        "#mentoros-approval-reason",
      );
      if (panelTa) {
        panelTa.addEventListener("input", () => {
          reasonDraft = panelTa.value;
        });
      }
      const modalTa = modal.querySelector<HTMLTextAreaElement>(
        "#mentoros-modal-reason",
      );
      if (modalTa) {
        modalTa.addEventListener("input", () => {
          modalReasonDraft = modalTa.value;
        });
      }
    };

    panel.addEventListener("click", async (event) => {
      const target = event.target;
      if (!(target instanceof HTMLElement)) {
        return;
      }

      const action = target.dataset.action;
      if (action === "sample") {
        await browser.runtime.sendMessage({
          type: "sampling:run",
          force: true,
        });
        await refresh();
      }
      if (action === "toggle") {
        const state = await getState();
        await browser.runtime.sendMessage({
          type: state.monitoringEnabled
            ? "monitoring:stop"
            : "monitoring:start",
        });
        await refresh();
      }
      if (action === "approval") {
        const textarea = panel.querySelector<HTMLTextAreaElement>(
          "#mentoros-approval-reason",
        );
        const childReason = textarea?.value.trim() ?? "";
        if (!childReason) {
          textarea?.focus();
          return;
        }

        await browser.runtime.sendMessage({
          type: "approval:create",
          requestedTarget: currentTarget(),
          childReason,
        });
        reasonDraft = "";
        await refresh();
      }
    });

    modal.addEventListener("click", async (event) => {
      const target = event.target;
      if (!(target instanceof HTMLElement)) return;
      const action = target.dataset.modalAction;
      if (!action) return;

      if (action === "return") {
        const state = await getState();
        const url = assignmentReturnUrl(state);
        if (url) {
          window.location.href = url;
        } else if (window.history.length > 1) {
          window.history.back();
        } else {
          window.location.href = "about:blank";
        }
        return;
      }

      if (action === "ask") {
        modalReasonOpen = true;
        await refresh();
        const ta = modal.querySelector<HTMLTextAreaElement>(
          "#mentoros-modal-reason",
        );
        ta?.focus();
        return;
      }

      if (action === "submit-approval") {
        const ta = modal.querySelector<HTMLTextAreaElement>(
          "#mentoros-modal-reason",
        );
        const reason = ta?.value.trim() ?? "";
        if (!reason) {
          ta?.focus();
          return;
        }
        await browser.runtime.sendMessage({
          type: "approval:create",
          requestedTarget: currentTarget(),
          childReason: reason,
        });
        modalReasonDraft = "";
        modalReasonOpen = false;
        await refresh();
      }
    });

    browser.storage.onChanged.addListener(() => {
      void refresh();
    });

    void refresh();
  },
});
