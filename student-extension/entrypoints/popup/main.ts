import type { ExtensionState } from "@/lib/state";

import { getState, patchState } from "@/lib/state";

const backendUrlInput =
  document.querySelector<HTMLInputElement>("#backend-url");
const sessionSelect =
  document.querySelector<HTMLSelectElement>("#session-select");
const refreshSessionsButton =
  document.querySelector<HTMLButtonElement>("#refresh-sessions");
const toggleMonitoringButton =
  document.querySelector<HTMLButtonElement>("#toggle-monitoring");
const sampleNowButton =
  document.querySelector<HTMLButtonElement>("#sample-now");
const sessionSummary =
  document.querySelector<HTMLDivElement>("#session-summary");
const statusCard = document.querySelector<HTMLDivElement>("#status-card");

function stateBadge(state: ExtensionState): string {
  const evaluation = state.lastEvaluation;
  if (!evaluation) {
    return state.monitoringEnabled ? "Watching" : "Idle";
  }

  const labels: Record<string, string> = {
    on_task: "On task",
    plausibly_related: "Related",
    off_task: "Off task",
    shortcut_seeking: "Shortcut seeking",
    needs_parent_approval: "Ask parent",
  };
  return labels[evaluation.classification.state] ?? "Watching";
}

function render(state: ExtensionState): void {
  if (
    !backendUrlInput ||
    !sessionSelect ||
    !toggleMonitoringButton ||
    !sampleNowButton ||
    !sessionSummary ||
    !statusCard
  ) {
    return;
  }

  backendUrlInput.value = state.backendUrl;

  sessionSelect.innerHTML = "";
  if (state.sessions.length === 0) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "No sessions found";
    sessionSelect.append(option);
  } else {
    for (const session of state.sessions) {
      const option = document.createElement("option");
      option.value = session.id;
      option.selected = session.id === state.selectedSessionId;
      option.textContent = `${session.child?.name ?? "Student"} • ${session.assignment?.title ?? "Assignment"}`;
      sessionSelect.append(option);
    }
  }

  const session = state.activeSession;
  sessionSummary.innerHTML = session
    ? `
      <div class="stack">
        <h2>${session.assignment?.title ?? "Assignment"}</h2>
        <p>${session.assignment?.description ?? "No assignment description yet."}</p>
        <p class="muted">${session.child?.name ?? "Student"} • ${session.assignment?.subject ?? "Subject"}</p>
      </div>
    `
    : `
      <div class="stack">
        <h2>No Session Selected</h2>
        <p>Refresh active sessions, then bind this extension to the study session you want to supervise.</p>
      </div>
    `;

  toggleMonitoringButton.textContent = state.monitoringEnabled
    ? "Pause Monitoring"
    : "Start Monitoring";

  const evaluation = state.lastEvaluation;
  statusCard.innerHTML = `
    <div class="stack">
      <h2>Status</h2>
      <div><span class="badge">${stateBadge(state)}</span></div>
      <p>${
        evaluation
          ? `Confidence ${(evaluation.classification.confidence * 100).toFixed(0)}%. ${evaluation.intervention.message ?? "No intervention needed."}`
          : "No evaluation yet."
      }</p>
      ${
        state.pendingApproval
          ? `<p class="muted">Pending approval: ${state.pendingApproval.requested_target}</p>`
          : ""
      }
      ${
        state.lastSampledAt
          ? `<p class="muted">Last sampled ${new Date(state.lastSampledAt).toLocaleTimeString()}</p>`
          : ""
      }
      ${
        state.lastError
          ? `<p style="color:#fca5a5;">${state.lastError}</p>`
          : ""
      }
    </div>
  `;
}

async function sendMessage<T>(message: object): Promise<T> {
  return browser.runtime.sendMessage(message) as Promise<T>;
}

async function initialize(): Promise<void> {
  const state = await sendMessage<ExtensionState>({ type: "popup:init" });
  render(state);
}

backendUrlInput?.addEventListener("change", async (event) => {
  const target = event.currentTarget;
  if (!(target instanceof HTMLInputElement)) {
    return;
  }

  const next = await patchState({
    backendUrl: target.value.trim() || "http://127.0.0.1:8000",
  });
  render(next);
  const refreshed = await sendMessage<ExtensionState>({
    type: "sessions:refresh",
  });
  render(refreshed);
});

sessionSelect?.addEventListener("change", async (event) => {
  const target = event.currentTarget;
  if (!(target instanceof HTMLSelectElement)) {
    return;
  }

  const state = await sendMessage<ExtensionState>({
    type: "session:select",
    sessionId: target.value,
  });
  render(state);
});

refreshSessionsButton?.addEventListener("click", async () => {
  render(await sendMessage<ExtensionState>({ type: "sessions:refresh" }));
});

toggleMonitoringButton?.addEventListener("click", async () => {
  const state = await getState();
  render(
    await sendMessage<ExtensionState>({
      type: state.monitoringEnabled ? "monitoring:stop" : "monitoring:start",
    }),
  );
});

sampleNowButton?.addEventListener("click", async () => {
  render(
    await sendMessage<ExtensionState>({
      type: "sampling:run",
      force: true,
    }),
  );
});

browser.storage.onChanged.addListener(async () => {
  render(await getState());
});

void initialize();
