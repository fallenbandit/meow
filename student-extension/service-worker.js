const DEFAULT_STATE = {
  backendUrl: "http://127.0.0.1:8000/api/v1",
  sessionId: "",
  monitorIntervalSeconds: 30,
  monitoringEnabled: false,
  session: null,
  assignment: null,
  lastSnapshot: null,
};

const MONITOR_ALARM = "mentoros-monitor";
const STOPWORDS = new Set([
  "about",
  "after",
  "again",
  "against",
  "assignment",
  "because",
  "before",
  "being",
  "could",
  "their",
  "there",
  "these",
  "this",
  "title",
  "subject",
  "with",
  "from",
  "into",
  "that",
  "will",
  "your",
  "what",
  "when",
  "where",
  "which",
  "would",
]);
const SHORTCUT_HOSTS = [
  "brainly.com",
  "chatgpt.com",
  "claude.ai",
  "coursehero.com",
  "chegg.com",
  "gemini.google.com",
  "quizlet.com",
  "quillbot.com",
];
const OFF_TASK_HOSTS = [
  "discord.com",
  "instagram.com",
  "netflix.com",
  "reddit.com",
  "roblox.com",
  "tiktok.com",
  "twitch.tv",
  "youtube.com",
];

chrome.runtime.onInstalled.addListener(async () => {
  const existing = await chrome.storage.local.get(DEFAULT_STATE);
  await chrome.storage.local.set({ ...DEFAULT_STATE, ...existing });
});

chrome.runtime.onStartup.addListener(async () => {
  const state = await getState();
  if (state.monitoringEnabled) {
    await scheduleMonitor(state.monitorIntervalSeconds);
  }
});

chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name !== MONITOR_ALARM) {
    return;
  }
  try {
    await sampleActiveTab();
  } catch (error) {
    console.error("MentorOS sampling alarm failed", error);
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  handleMessage(message)
    .then((result) => sendResponse({ ok: true, ...result }))
    .catch((error) =>
      sendResponse({
        ok: false,
        error: error instanceof Error ? error.message : String(error),
      }),
    );
  return true;
});

async function handleMessage(message) {
  switch (message?.type) {
    case "getState":
      return { state: await getState() };
    case "saveSettings":
      return {
        state: await saveState({
          backendUrl: message.payload.backendUrl,
          sessionId: message.payload.sessionId,
          monitorIntervalSeconds: clampMonitorInterval(
            message.payload.monitorIntervalSeconds,
          ),
        }),
      };
    case "hydrateSession":
      return { state: await hydrateSessionContext() };
    case "sampleNow":
      await sampleActiveTab();
      return { state: await getState() };
    case "startMonitoring":
      return { state: await startMonitoring() };
    case "stopMonitoring":
      return { state: await stopMonitoring() };
    default:
      return { state: await getState() };
  }
}

async function getState() {
  return chrome.storage.local.get(DEFAULT_STATE);
}

async function saveState(patch) {
  await chrome.storage.local.set(patch);
  return getState();
}

async function hydrateSessionContext() {
  const state = await getState();
  if (!state.sessionId) {
    throw new Error("Session ID is required.");
  }

  const session = await apiRequest(`/sessions/${state.sessionId}`, state);
  const assignment = await apiRequest(
    `/assignments/${session.assignment_id}`,
    state,
  );

  return saveState({ session, assignment });
}

async function startMonitoring() {
  let state = await getState();
  if (!state.sessionId) {
    throw new Error("Set a session ID before starting monitoring.");
  }
  if (!state.assignment) {
    state = await hydrateSessionContext();
  }

  await scheduleMonitor(state.monitorIntervalSeconds);
  await chrome.storage.local.set({ monitoringEnabled: true });
  await sampleActiveTab();
  return getState();
}

async function stopMonitoring() {
  await chrome.alarms.clear(MONITOR_ALARM);
  await chrome.storage.local.set({ monitoringEnabled: false });
  await clearBanners();
  return getState();
}

async function scheduleMonitor(intervalSeconds) {
  const periodInMinutes = Math.max(intervalSeconds, 30) / 60;
  await chrome.alarms.clear(MONITOR_ALARM);
  await chrome.alarms.create(MONITOR_ALARM, { periodInMinutes });
}

async function sampleActiveTab() {
  let state = await getState();
  if (!state.monitoringEnabled) {
    return;
  }
  if (!state.assignment) {
    state = await hydrateSessionContext();
  }

  const [tab] = await chrome.tabs.query({
    active: true,
    lastFocusedWindow: true,
  });
  if (!tab || !tab.id || !tab.url || !isTrackableUrl(tab.url)) {
    return;
  }

  const analysis = classifyTab(tab, state.assignment);
  const snapshot = {
    sampledAt: new Date().toISOString(),
    activeWindowTitle: tab.title ?? tab.url,
    screenContext: tab.url,
    state: analysis.state,
    confidence: analysis.confidence,
    reason: analysis.reason,
  };

  await postEvents(buildEvents(state.sessionId, snapshot));
  await pushBanner(tab.id, state.assignment, snapshot);
  await chrome.storage.local.set({ lastSnapshot: snapshot });
}

function buildEvents(sessionId, snapshot) {
  const events = [
    {
      session_id: sessionId,
      event_type: "window_changed",
      screen_context: snapshot.screenContext,
      active_window_title: snapshot.activeWindowTitle,
    },
    {
      session_id: sessionId,
      event_type: "alignment_scored",
      screen_context: snapshot.screenContext,
      active_window_title: snapshot.activeWindowTitle,
      state: snapshot.state,
      confidence: snapshot.confidence,
    },
  ];

  if (snapshot.state === "shortcut_seeking") {
    events.push({
      session_id: sessionId,
      event_type: "shortcut_detected",
      screen_context: snapshot.screenContext,
      active_window_title: snapshot.activeWindowTitle,
      state: snapshot.state,
      confidence: snapshot.confidence,
    });
  } else if (snapshot.state === "off_task") {
    events.push({
      session_id: sessionId,
      event_type: "drift_detected",
      screen_context: snapshot.screenContext,
      active_window_title: snapshot.activeWindowTitle,
      state: snapshot.state,
      confidence: snapshot.confidence,
    });
  }

  return events;
}

function classifyTab(tab, assignment) {
  const url = tab.url ?? "";
  const host = safeHostname(url);
  const title = (tab.title ?? "").toLowerCase();
  const keywords = extractKeywords(assignment);

  const allowedResources = assignment.allowed_resources ?? [];
  const allowedMatch = allowedResources.some((resource) =>
    url.toLowerCase().includes(resource.toLowerCase()),
  );
  const shortcutMatch = SHORTCUT_HOSTS.some((candidate) =>
    host.includes(candidate),
  );
  const offTaskMatch = OFF_TASK_HOSTS.some((candidate) => host.includes(candidate));
  const keywordHits = keywords.filter(
    (keyword) => title.includes(keyword) || url.toLowerCase().includes(keyword),
  ).length;

  if (shortcutMatch && !allowedMatch) {
    return {
      state: "shortcut_seeking",
      confidence: 0.94,
      reason: "shortcut domain matched",
    };
  }

  if (allowedMatch) {
    return {
      state: "on_task",
      confidence: 0.86,
      reason: "allowed resource matched",
    };
  }

  if (keywordHits >= 2) {
    return {
      state: "plausibly_related",
      confidence: 0.71,
      reason: "assignment keywords matched tab metadata",
    };
  }

  if (offTaskMatch) {
    return {
      state: "off_task",
      confidence: 0.92,
      reason: "off-task domain matched",
    };
  }

  return {
    state: "off_task",
    confidence: 0.58,
    reason: "no assignment or allowed resource matches",
  };
}

function extractKeywords(assignment) {
  return `${assignment.title ?? ""} ${assignment.subject ?? ""} ${assignment.description ?? ""}`
    .toLowerCase()
    .split(/[^a-z0-9]+/g)
    .filter((token) => token.length >= 4 && !STOPWORDS.has(token));
}

async function pushBanner(tabId, assignment, snapshot) {
  await ensureContentScript(tabId);
  try {
    await chrome.tabs.sendMessage(tabId, {
      type: "mentoros:set-banner",
      payload: {
        assignmentTitle: assignment.title ?? "Assignment",
        assignmentSubject: assignment.subject ?? "Study session",
        state: snapshot.state,
        confidence: snapshot.confidence,
        activeHost: safeHostname(snapshot.screenContext),
        reason: snapshot.reason,
      },
    });
  } catch (error) {
    console.warn("MentorOS banner update failed", error);
  }
}

async function clearBanners() {
  const tabs = await chrome.tabs.query({});
  await Promise.all(
    tabs
      .filter((tab) => tab.id)
      .map((tab) =>
        chrome.tabs
          .sendMessage(tab.id, { type: "mentoros:clear-banner" })
          .catch(() => undefined),
      ),
  );
}

async function ensureContentScript(tabId) {
  try {
    await chrome.tabs.sendMessage(tabId, { type: "mentoros:ping" });
    return;
  } catch {
    await chrome.scripting.executeScript({
      target: { tabId },
      files: ["content-script.js"],
    });
  }
}

async function postEvents(events) {
  const state = await getState();
  await apiRequest("/events", state, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(events),
  });
}

async function apiRequest(path, state, init = {}) {
  const url = `${state.backendUrl}${path}`;
  const response = await fetch(url, init);
  if (!response.ok) {
    throw new Error(`${init.method ?? "GET"} ${path} failed: ${response.status}`);
  }
  return response.json();
}

function safeHostname(rawUrl) {
  try {
    return new URL(rawUrl).hostname;
  } catch {
    return rawUrl;
  }
}

function clampMonitorInterval(value) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    return DEFAULT_STATE.monitorIntervalSeconds;
  }
  return Math.max(30, Math.min(Math.round(parsed), 300));
}

function isTrackableUrl(url) {
  return /^https?:/i.test(url);
}
