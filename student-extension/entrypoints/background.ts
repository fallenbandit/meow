import { MentorApi } from "@/lib/api";
import type { ChromebookEvaluation } from "@/lib/contracts";
import type { ExtensionMessage } from "@/lib/messages";
import { getState, patchState, resetTransientState } from "@/lib/state";

const MONITORING_ALARM = "mentoros-monitor";
const SAMPLE_THROTTLE_MS = 8_000;
const DNR_ALLOW_RULE_ID_START = 900_000;
const DNR_NAVIGATION_RESOURCE_TYPES: Array<"main_frame" | "sub_frame"> = [
  "main_frame",
  "sub_frame",
];

let lastSampleStartedAt = 0;

function apiFor(baseUrl: string): MentorApi {
  return new MentorApi(baseUrl);
}

function isRegularWebUrl(url: string | null | undefined): url is string {
  return Boolean(
    url && (url.startsWith("http://") || url.startsWith("https://")),
  );
}

async function updateBadge(
  evaluation: ChromebookEvaluation | null,
): Promise<void> {
  const mapping: Record<string, { text: string; color: string }> = {
    on_task: { text: "ON", color: "#166534" },
    plausibly_related: { text: "OK", color: "#1d4ed8" },
    off_task: { text: "OFF", color: "#b91c1c" },
    shortcut_seeking: { text: "CUT", color: "#b45309" },
    needs_parent_approval: { text: "ASK", color: "#7c3aed" },
  };

  if (!evaluation) {
    await browser.action.setBadgeText({ text: "" });
    return;
  }

  const badge = mapping[evaluation.classification.state] ?? {
    text: "ON",
    color: "#0f766e",
  };
  await browser.action.setBadgeBackgroundColor({ color: badge.color });
  await browser.action.setBadgeText({ text: badge.text });
}

async function syncSelectedSession(api: MentorApi, sessionId: string | null) {
  if (!sessionId) {
    await syncAssignmentAllowRules([]);
    await patchState({
      activeSession: null,
      selectedSessionId: null,
      pendingApproval: null,
    });
    return;
  }

  const session = await api.getSession(sessionId);
  const pendingApprovals = await api.listPendingApprovals(session.id);
  await syncAssignmentAllowRules(session.assignment?.allowed_resources ?? []);
  await patchState({
    activeSession: session,
    selectedSessionId: session.id,
    pendingApproval: pendingApprovals[0] ?? null,
  });
}

function extractRegistrableDomain(value: string): string | null {
  try {
    const url = new URL(
      value.startsWith("http://") || value.startsWith("https://")
        ? value
        : `https://${value}`,
    );
    const hostname = url.hostname.toLowerCase();
    if (!hostname) {
      return null;
    }

    const parts = hostname.split(".").filter(Boolean);
    if (parts.length < 2) {
      return null;
    }

    const multiLabelSuffixes = new Set([
      "co.uk",
      "ac.uk",
      "gov.uk",
      "org.uk",
      "com.au",
      "edu.au",
      "gov.au",
      "co.nz",
      "ac.nz",
      "co.jp",
      "ac.jp",
    ]);
    const lastTwo = parts.slice(-2).join(".");
    if (parts.length >= 3 && multiLabelSuffixes.has(lastTwo)) {
      return parts.slice(-3).join(".");
    }

    return parts.slice(-2).join(".");
  } catch {
    return null;
  }
}

async function syncAssignmentAllowRules(
  allowedResources: string[],
): Promise<void> {
  const uniqueDomains = [
    ...new Set(
      allowedResources
        .map((entry) => extractRegistrableDomain(entry))
        .filter((entry): entry is string => Boolean(entry)),
    ),
  ];

  const existingRules = await browser.declarativeNetRequest.getSessionRules();
  const addRules = uniqueDomains.map((domain, index) => ({
    id: DNR_ALLOW_RULE_ID_START + index,
    priority: 10,
    action: { type: "allow" as const },
    condition: {
      urlFilter: `||${domain}^`,
      resourceTypes: DNR_NAVIGATION_RESOURCE_TYPES,
    },
  }));

  await browser.declarativeNetRequest.updateSessionRules({
    removeRuleIds: existingRules.map((rule) => rule.id),
    addRules,
  });
}

async function refreshSessions(): Promise<void> {
  const state = await getState();
  const api = apiFor(state.backendUrl);

  let sessions = await api.listSessions("active");
  if (sessions.length === 0) {
    sessions = await api.listSessions("");
  }

  const selectedSessionId =
    state.selectedSessionId &&
    sessions.some((session) => session.id === state.selectedSessionId)
      ? state.selectedSessionId
      : (sessions[0]?.id ?? null);

  await patchState({
    sessions,
    selectedSessionId,
  });
  await syncSelectedSession(api, selectedSessionId);
}

async function setMonitoringEnabled(enabled: boolean): Promise<void> {
  await patchState({
    monitoringEnabled: enabled,
    lastError: null,
  });
  if (enabled) {
    await browser.alarms.create(MONITORING_ALARM, {
      periodInMinutes: 0.5,
    });
  } else {
    await browser.alarms.clear(MONITORING_ALARM);
    await updateBadge(null);
  }
}

async function getActiveTabSnapshot(): Promise<{
  windowTitle: string;
  url: string | null;
} | null> {
  const tabs = await browser.tabs.query({
    currentWindow: true,
  });

  const activeWebTab = tabs.find(
    (tab) => tab.active && isRegularWebUrl(tab.url),
  );
  const fallbackWebTab = [...tabs]
    .filter((tab) => isRegularWebUrl(tab.url))
    .sort(
      (left, right) => (right.lastAccessed ?? 0) - (left.lastAccessed ?? 0),
    )[0];
  const chosenTab = activeWebTab ?? fallbackWebTab;
  if (!chosenTab || !isRegularWebUrl(chosenTab.url)) {
    return null;
  }

  return {
    windowTitle: chosenTab.title ?? "Untitled tab",
    url: chosenTab.url,
  };
}

async function sampleActiveTab(options?: {
  force?: boolean;
  reason?: string;
}): Promise<void> {
  const state = await getState();
  const force = options?.force ?? false;
  if (!force && !state.monitoringEnabled) {
    return;
  }

  if (!state.selectedSessionId) {
    await patchState({
      lastError: "Choose an active session before monitoring.",
    });
    return;
  }

  const now = Date.now();
  if (!force && now - lastSampleStartedAt < SAMPLE_THROTTLE_MS) {
    return;
  }

  const snapshot = await getActiveTabSnapshot();
  if (!snapshot) {
    if (options?.reason === "manual") {
      await patchState({
        lastError: "MentorOS can only monitor regular web tabs.",
        lastSampledAt: new Date().toISOString(),
      });
    }
    return;
  }

  lastSampleStartedAt = now;

  const api = apiFor(state.backendUrl);

  try {
    const evaluation = await api.evaluateSnapshot({
      sessionId: state.selectedSessionId,
      windowTitle: snapshot.windowTitle,
      url: snapshot.url,
    });

    await patchState({
      lastEvaluation: evaluation,
      pendingApproval: evaluation.pending_approval ?? null,
      lastError: null,
      lastSampledAt: new Date().toISOString(),
    });
    await updateBadge(evaluation);
  } catch (error) {
    await patchState({
      lastError: error instanceof Error ? error.message : "Sampling failed.",
      lastSampledAt: new Date().toISOString(),
    });
  }
}

async function createApproval(message: {
  requestedTarget: string;
  childReason: string;
}): Promise<void> {
  const state = await getState();
  if (!state.selectedSessionId) {
    await patchState({
      lastError: "Choose a session before requesting approval.",
    });
    return;
  }

  try {
    const approval = await apiFor(state.backendUrl).createApproval({
      sessionId: state.selectedSessionId,
      requestedTarget: message.requestedTarget,
      childReason: message.childReason,
    });

    await patchState({
      pendingApproval: approval,
      lastError: null,
    });
  } catch (error) {
    await patchState({
      lastError:
        error instanceof Error ? error.message : "Approval request failed.",
    });
  }
}

async function bootstrap(): Promise<void> {
  const state = await getState();
  await resetTransientState();
  await refreshSessions();
  if (state.monitoringEnabled) {
    await setMonitoringEnabled(true);
  }
}

export default defineBackground(() => {
  void bootstrap();

  browser.runtime.onInstalled.addListener(() => {
    void bootstrap();
  });

  browser.runtime.onStartup.addListener(() => {
    void bootstrap();
  });

  browser.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === MONITORING_ALARM) {
      void sampleActiveTab({ reason: "alarm" });
    }
  });

  browser.tabs.onActivated.addListener(() => {
    void sampleActiveTab({ reason: "tab-activated" });
  });

  browser.tabs.onUpdated.addListener((_tabId, changeInfo, tab) => {
    if (tab.active && changeInfo.status === "complete") {
      void sampleActiveTab({ reason: "tab-updated" });
    }
  });

  browser.windows.onFocusChanged.addListener(() => {
    void sampleActiveTab({ reason: "window-focus" });
  });

  browser.runtime.onMessage.addListener(async (message: ExtensionMessage) => {
    try {
      switch (message.type) {
        case "popup:init":
          await refreshSessions();
          return await getState();
        case "sessions:refresh":
          await refreshSessions();
          return await getState();
        case "session:select":
          await syncSelectedSession(
            apiFor((await getState()).backendUrl),
            message.sessionId,
          );
          return await getState();
        case "monitoring:start":
          await setMonitoringEnabled(true);
          await sampleActiveTab({ force: true, reason: "start" });
          return await getState();
        case "monitoring:stop":
          await setMonitoringEnabled(false);
          return await getState();
        case "sampling:run":
          await sampleActiveTab({
            force: message.force ?? true,
            reason: "manual",
          });
          return await getState();
        case "approval:create":
          await createApproval(message);
          return await getState();
        default:
          return await getState();
      }
    } catch (error) {
      return await patchState({
        lastError:
          error instanceof Error
            ? error.message
            : "Unexpected extension error.",
      });
    }
  });
});
