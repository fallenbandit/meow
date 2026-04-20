const backendUrlInput = document.getElementById("backend-url");
const sessionIdInput = document.getElementById("session-id");
const intervalInput = document.getElementById("interval");
const assignmentEl = document.getElementById("assignment");
const lastStateEl = document.getElementById("last-state");
const lastPageEl = document.getElementById("last-page");
const messageEl = document.getElementById("message");
const monitorPillEl = document.getElementById("monitor-pill");

document.getElementById("load-context").addEventListener("click", async () => {
  await saveSettings();
  const response = await sendMessage({ type: "hydrateSession" });
  renderState(response.state, "Session context loaded.");
});

document.getElementById("sample-now").addEventListener("click", async () => {
  await saveSettings();
  const response = await sendMessage({ type: "sampleNow" });
  renderState(response.state, "Sample captured from the active tab.");
});

document.getElementById("start").addEventListener("click", async () => {
  await saveSettings();
  const response = await sendMessage({ type: "startMonitoring" });
  renderState(response.state, "Monitoring started.");
});

document.getElementById("stop").addEventListener("click", async () => {
  const response = await sendMessage({ type: "stopMonitoring" });
  renderState(response.state, "Monitoring stopped.");
});

async function init() {
  const response = await sendMessage({ type: "getState" });
  renderState(response.state);
}

async function saveSettings() {
  const response = await sendMessage({
    type: "saveSettings",
    payload: {
      backendUrl: backendUrlInput.value.trim(),
      sessionId: sessionIdInput.value.trim(),
      monitorIntervalSeconds: Number(intervalInput.value),
    },
  });
  renderState(response.state);
  return response.state;
}

async function sendMessage(message) {
  const response = await chrome.runtime.sendMessage(message);
  if (!response?.ok) {
    renderError(response?.error ?? "Unknown extension error.");
    throw new Error(response?.error ?? "Unknown extension error.");
  }
  clearError();
  return response;
}

function renderState(state, message) {
  backendUrlInput.value = state.backendUrl ?? "";
  sessionIdInput.value = state.sessionId ?? "";
  intervalInput.value = String(state.monitorIntervalSeconds ?? 30);

  if (state.assignment) {
    assignmentEl.textContent = `${state.assignment.title} (${state.assignment.subject})`;
  } else {
    assignmentEl.textContent = "Not loaded";
  }

  if (state.lastSnapshot) {
    lastStateEl.textContent = `${state.lastSnapshot.state} (${Math.round(
      (state.lastSnapshot.confidence ?? 0) * 100,
    )}%)`;
    lastPageEl.textContent = state.lastSnapshot.screenContext;
  } else {
    lastStateEl.textContent = "No samples yet";
    lastPageEl.textContent = "No samples yet";
  }

  monitorPillEl.textContent = state.monitoringEnabled
    ? "Monitoring active"
    : "Idle";
  monitorPillEl.style.background = state.monitoringEnabled
    ? "#dcfce7"
    : "#eff6ff";
  monitorPillEl.style.color = state.monitoringEnabled ? "#166534" : "#1d4ed8";

  if (message) {
    messageEl.textContent = message;
  }
}

function renderError(error) {
  messageEl.textContent = error;
  messageEl.classList.add("error");
}

function clearError() {
  messageEl.classList.remove("error");
}

void init();
