import { invoke } from '@tauri-apps/api/core';
import { listen } from '@tauri-apps/api/event';
import { startTransition, useEffect, useMemo, useState } from 'react';

type SessionState = 'idle' | 'active' | 'paused' | 'ended';
type SessionAction = 'start' | 'pause' | 'resume' | 'stop' | 'reset';

type ApiChild = {
  id: string;
  name: string;
  grade_band?: string | null;
  parent_id: string;
  created_at: string;
};

type ApiAssignment = {
  id: string;
  title: string;
  subject: string;
  description?: string | null;
  allowed_resources?: string[] | null;
  due_date?: string | null;
  source_type: string;
  created_at: string;
};

type ApiSession = {
  id: string;
  child_id: string;
  assignment_id: string;
  started_at: string;
  ended_at?: string | null;
  status: string;
  child?: ApiChild | null;
  assignment?: ApiAssignment | null;
};

type ApiApprovalRequest = {
  id: string;
  session_id: string;
  requested_target: string;
  child_reason?: string | null;
  screenshot_ref_temporary?: string | null;
  status: string;
  parent_response?: string | null;
  created_at: string;
  resolved_at?: string | null;
};

type ApiClassification = {
  state: string;
  confidence: number;
  suggested_intervention?: string | null;
  trigger_parent_request: boolean;
  reasoning?: string | null;
};

type ApiIntervention = {
  should_intervene: boolean;
  intervention_type?: string | null;
  message?: string | null;
  trigger_parent_request: boolean;
  requires_explicit_child_request: boolean;
};

type ApiEvaluationResponse = {
  session_id: string;
  assignment: ApiAssignment;
  classification: ApiClassification;
  intervention: ApiIntervention;
  pending_approval?: ApiApprovalRequest | null;
};

type ObservedWindow = {
  appName: string;
  windowTitle: string;
  processPath: string;
  processId: number;
  windowId: string;
  observedAt: string;
};

type EvaluationSummary = {
  observedAt: string;
  screenshotAttached: boolean;
  response: ApiEvaluationResponse;
};

type ShellSnapshot = {
  currentState: SessionState;
  startedAt: string | null;
  allowedTransitions: SessionState[];
  eventTypes: string[];
  alignmentStates: string[];
  windowVisible: boolean;
  windowLabel: string;
  runtimeFlavor: string;
  backendUrl: string;
  sessions: ApiSession[];
  selectedSessionId: string | null;
  selectedSession: ApiSession | null;
  monitoringEnabled: boolean;
  captureEnabled: boolean;
  lastWindow: ObservedWindow | null;
  lastEvaluation: EvaluationSummary | null;
  pendingApproval: ApiApprovalRequest | null;
  lastError: string | null;
};

const ACTION_LABELS: Record<SessionAction, string> = {
  start: 'Start supervision',
  pause: 'Pause supervision',
  resume: 'Resume supervision',
  stop: 'Stop supervision',
  reset: 'Reset shell',
};

const STATE_COPY: Record<SessionState, string> = {
  idle: 'Bind a live session, then start the watcher loop from the native runtime.',
  active:
    'The watcher is polling the focused desktop window and sending aligned snapshots upstream.',
  paused: 'Monitoring is paused locally. The selected backend session stays intact.',
  ended: 'The local supervision run ended. Reset to clear local activity and start again.',
};

async function getShellSnapshot(): Promise<ShellSnapshot> {
  return invoke<ShellSnapshot>('get_shell_snapshot');
}

async function refreshSessions(): Promise<ShellSnapshot> {
  return invoke<ShellSnapshot>('refresh_sessions');
}

async function transitionSession(action: SessionAction): Promise<ShellSnapshot> {
  return invoke<ShellSnapshot>('transition_session', { action });
}

async function selectSession(sessionId: string | null): Promise<ShellSnapshot> {
  return invoke<ShellSnapshot>('select_session', { sessionId });
}

async function updateBackendUrl(backendUrl: string): Promise<ShellSnapshot> {
  return invoke<ShellSnapshot>('set_backend_url', { backendUrl });
}

function formatTimestamp(value: string | null | undefined): string {
  if (!value) {
    return 'Not available';
  }

  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return parsed.toLocaleString();
}

function formatConfidence(value: number | undefined): string {
  if (typeof value !== 'number') {
    return 'n/a';
  }

  return `${Math.round(value * 100)}%`;
}

function statusTone(state: string | undefined): string {
  if (!state) {
    return 'idle';
  }

  if (state === 'shortcut_seeking' || state === 'off_task') {
    return 'alert';
  }

  if (state === 'plausibly_related') {
    return 'paused';
  }

  if (state === 'on_task') {
    return 'active';
  }

  return 'idle';
}

export function App() {
  const [snapshot, setSnapshot] = useState<ShellSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState<SessionAction | null>(null);
  const [savingBackend, setSavingBackend] = useState(false);
  const [refreshingSessions, setRefreshingSessions] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [backendDraft, setBackendDraft] = useState('http://127.0.0.1:8000');

  useEffect(() => {
    let mounted = true;

    const hydrate = async () => {
      try {
        const next = await getShellSnapshot();
        if (!mounted) {
          return;
        }

        startTransition(() => {
          setSnapshot(next);
          setBackendDraft(next.backendUrl);
          setError(null);
        });
      } catch (cause) {
        if (!mounted) {
          return;
        }
        setError(String(cause));
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    };

    const refreshRemote = async () => {
      try {
        const next = await refreshSessions();
        if (!mounted) {
          return;
        }

        startTransition(() => {
          setSnapshot(next);
          setBackendDraft(next.backendUrl);
          setError(null);
        });
      } catch (cause) {
        if (mounted) {
          setError(String(cause));
        }
      }
    };

    void hydrate();
    void refreshRemote();

    const timer = window.setInterval(() => {
      void hydrate();
    }, 2500);

    let unlistenEvaluation: (() => void) | undefined;
    let unlistenIntervention: (() => void) | undefined;

    void listen<ApiEvaluationResponse>('mentoros://evaluation', async () => {
      const next = await getShellSnapshot();
      if (!mounted) {
        return;
      }
      startTransition(() => {
        setSnapshot(next);
        setBackendDraft(next.backendUrl);
      });
    }).then((unsubscribe) => {
      unlistenEvaluation = unsubscribe;
    });

    void listen<ApiIntervention>('mentoros://intervention', async () => {
      const next = await getShellSnapshot();
      if (!mounted) {
        return;
      }
      startTransition(() => {
        setSnapshot(next);
        setBackendDraft(next.backendUrl);
      });
    }).then((unsubscribe) => {
      unlistenIntervention = unsubscribe;
    });

    return () => {
      mounted = false;
      window.clearInterval(timer);
      unlistenEvaluation?.();
      unlistenIntervention?.();
    };
  }, []);

  const availableActions = useMemo(() => {
    if (!snapshot) {
      return [] as SessionAction[];
    }

    return snapshot.allowedTransitions.map((transition) => {
      switch (transition) {
        case 'active':
          return snapshot.currentState === 'paused' ? 'resume' : 'start';
        case 'paused':
          return 'pause';
        case 'ended':
          return 'stop';
        case 'idle':
          return 'reset';
        default: {
          const exhaustiveCheck: never = transition;
          return exhaustiveCheck;
        }
      }
    });
  }, [snapshot]);

  const selectedAssignment = snapshot?.selectedSession?.assignment ?? null;
  const selectedChild = snapshot?.selectedSession?.child ?? null;
  const lastEvaluation = snapshot?.lastEvaluation ?? null;

  const handleRefresh = async () => {
    setLoading(true);
    try {
      const next = await getShellSnapshot();
      setSnapshot(next);
      setBackendDraft(next.backendUrl);
      setError(null);
    } catch (cause) {
      setError(String(cause));
    } finally {
      setLoading(false);
    }
  };

  const handleRefreshSessions = async () => {
    setRefreshingSessions(true);
    try {
      const next = await refreshSessions();
      setSnapshot(next);
      setBackendDraft(next.backendUrl);
      setError(null);
    } catch (cause) {
      setError(String(cause));
    } finally {
      setRefreshingSessions(false);
    }
  };

  const handleAction = async (action: SessionAction) => {
    setBusyAction(action);
    try {
      const next = await transitionSession(action);
      setSnapshot(next);
      setBackendDraft(next.backendUrl);
      setError(null);
    } catch (cause) {
      setError(String(cause));
    } finally {
      setBusyAction(null);
    }
  };

  const handleSelectSession = async (value: string) => {
    try {
      const next = await selectSession(value || null);
      setSnapshot(next);
      setBackendDraft(next.backendUrl);
      setError(null);
    } catch (cause) {
      setError(String(cause));
    }
  };

  const handleSaveBackendUrl = async () => {
    setSavingBackend(true);
    try {
      const next = await updateBackendUrl(backendDraft);
      setSnapshot(next);
      setBackendDraft(next.backendUrl);
      setError(null);
    } catch (cause) {
      setError(String(cause));
    } finally {
      setSavingBackend(false);
    }
  };

  return (
    <main className="shell">
      <section className="hero panel">
        <div>
          <p className="eyebrow">MentorOS Native Runtime</p>
          <h1>Desktop supervision now runs through the Tauri adapter.</h1>
          <p className="lede">
            Rust owns the watcher loop, backend integration, and native shell state. The frontend
            only binds a session and renders live supervision state.
          </p>
        </div>
        <div className="hero-actions">
          <button
            className="button button-primary"
            disabled={loading}
            onClick={() => void handleRefresh()}
            type="button"
          >
            {loading ? 'Refreshing…' : 'Refresh shell'}
          </button>
        </div>
      </section>

      {error ? <section className="panel error-banner">{error}</section> : null}
      {snapshot?.lastError ? (
        <section className="panel warning-banner">{snapshot.lastError}</section>
      ) : null}

      <section className="grid grid-hero">
        <article className="panel">
          <div className="panel-header">
            <p className="eyebrow">Backend binding</p>
            <span className={`status status-${snapshot?.currentState ?? 'idle'}`}>
              {snapshot?.currentState ?? 'loading'}
            </span>
          </div>
          <h2>Desktop shell state</h2>
          <p>{snapshot ? STATE_COPY[snapshot.currentState] : 'Loading shell state.'}</p>
          <label className="field">
            <span>Backend URL</span>
            <div className="inline-form">
              <input
                onChange={(event) => setBackendDraft(event.target.value)}
                type="text"
                value={backendDraft}
              />
              <button
                className="button"
                disabled={savingBackend || !backendDraft.trim()}
                onClick={() => void handleSaveBackendUrl()}
                type="button"
              >
                {savingBackend ? 'Saving…' : 'Save'}
              </button>
            </div>
          </label>
          <dl className="facts">
            <div>
              <dt>Started at</dt>
              <dd>{formatTimestamp(snapshot?.startedAt)}</dd>
            </div>
            <div>
              <dt>Monitoring enabled</dt>
              <dd>{snapshot?.monitoringEnabled ? 'Yes' : 'No'}</dd>
            </div>
            <div>
              <dt>Screenshot capture</dt>
              <dd>{snapshot?.captureEnabled ? 'Attached when possible' : 'Disabled'}</dd>
            </div>
            <div>
              <dt>Runtime</dt>
              <dd>{snapshot?.runtimeFlavor ?? 'tauri'}</dd>
            </div>
          </dl>
        </article>

        <article className="panel">
          <div className="panel-header">
            <p className="eyebrow">Live session binding</p>
            <button
              className="button"
              disabled={refreshingSessions}
              onClick={() => void handleRefreshSessions()}
              type="button"
            >
              {refreshingSessions ? 'Refreshing…' : 'Refresh sessions'}
            </button>
          </div>
          <h2>Attach to an active session</h2>
          <p>
            The desktop shell binds to the same backend session model the Chromebook adapter uses.
          </p>
          <label className="field">
            <span>Active session</span>
            <select
              onChange={(event) => void handleSelectSession(event.target.value)}
              value={snapshot?.selectedSessionId ?? ''}
            >
              <option value="">Choose a live session</option>
              {snapshot?.sessions.map((session) => (
                <option key={session.id} value={session.id}>
                  {session.child?.name ?? session.child_id} ·{' '}
                  {session.assignment?.title ?? session.assignment_id}
                </option>
              ))}
            </select>
          </label>
          <div className="session-meta">
            <div>
              <span className="meta-label">Child</span>
              <strong>{selectedChild?.name ?? 'No session selected'}</strong>
            </div>
            <div>
              <span className="meta-label">Assignment</span>
              <strong>{selectedAssignment?.title ?? 'Waiting for selection'}</strong>
            </div>
            <div>
              <span className="meta-label">Subject</span>
              <strong>{selectedAssignment?.subject ?? 'n/a'}</strong>
            </div>
          </div>
          <div className="action-grid">
            {availableActions.length ? (
              availableActions.map((action) => (
                <button
                  className="button"
                  disabled={busyAction !== null}
                  key={action}
                  onClick={() => void handleAction(action)}
                  type="button"
                >
                  {busyAction === action ? 'Working…' : ACTION_LABELS[action]}
                </button>
              ))
            ) : (
              <div className="empty-state">No lifecycle actions available yet.</div>
            )}
          </div>
        </article>
      </section>

      <section className="grid">
        <article className="panel">
          <div className="panel-header">
            <p className="eyebrow">Observed activity</p>
            <span
              className={`status status-${statusTone(lastEvaluation?.response.classification.state)}`}
            >
              {lastEvaluation?.response.classification.state ?? 'waiting'}
            </span>
          </div>
          <h2>Focused desktop window</h2>
          {snapshot?.lastWindow ? (
            <dl className="facts facts-stack">
              <div>
                <dt>App</dt>
                <dd>{snapshot.lastWindow.appName}</dd>
              </div>
              <div>
                <dt>Title</dt>
                <dd>{snapshot.lastWindow.windowTitle}</dd>
              </div>
              <div>
                <dt>Process</dt>
                <dd>{snapshot.lastWindow.processPath}</dd>
              </div>
              <div>
                <dt>Observed</dt>
                <dd>{formatTimestamp(snapshot.lastWindow.observedAt)}</dd>
              </div>
            </dl>
          ) : (
            <div className="empty-state">No window sampled yet.</div>
          )}
        </article>

        <article className="panel">
          <div className="panel-header">
            <p className="eyebrow">Evaluation</p>
            <span
              className={`status status-${statusTone(lastEvaluation?.response.classification.state)}`}
            >
              {lastEvaluation
                ? formatConfidence(lastEvaluation.response.classification.confidence)
                : 'n/a'}
            </span>
          </div>
          <h2>Latest backend decision</h2>
          {lastEvaluation ? (
            <>
              <p className="lede">
                {lastEvaluation.response.intervention.message ??
                  lastEvaluation.response.classification.suggested_intervention ??
                  'No intervention message for the last evaluation.'}
              </p>
              <dl className="facts facts-stack">
                <div>
                  <dt>Assignment</dt>
                  <dd>{lastEvaluation.response.assignment.title}</dd>
                </div>
                <div>
                  <dt>State</dt>
                  <dd>{lastEvaluation.response.classification.state}</dd>
                </div>
                <div>
                  <dt>Intervention</dt>
                  <dd>{lastEvaluation.response.intervention.intervention_type ?? 'none'}</dd>
                </div>
                <div>
                  <dt>Screenshot</dt>
                  <dd>
                    {lastEvaluation.screenshotAttached ? 'Attached to request' : 'Not attached'}
                  </dd>
                </div>
              </dl>
            </>
          ) : (
            <div className="empty-state">Start supervision to produce a live evaluation.</div>
          )}
        </article>
      </section>

      <section className="grid">
        <article className="panel">
          <div className="panel-header">
            <p className="eyebrow">Approvals</p>
          </div>
          <h2>Pending parent review</h2>
          {snapshot?.pendingApproval ? (
            <dl className="facts facts-stack">
              <div>
                <dt>Target</dt>
                <dd>{snapshot.pendingApproval.requested_target}</dd>
              </div>
              <div>
                <dt>Reason</dt>
                <dd>{snapshot.pendingApproval.child_reason ?? 'No child reason captured'}</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>{snapshot.pendingApproval.status}</dd>
              </div>
              <div>
                <dt>Requested at</dt>
                <dd>{formatTimestamp(snapshot.pendingApproval.created_at)}</dd>
              </div>
            </dl>
          ) : (
            <div className="empty-state">No pending parent approval for the bound session.</div>
          )}
        </article>

        <article className="panel">
          <div className="panel-header">
            <p className="eyebrow">Shared contracts</p>
          </div>
          <h2>Core vocabulary</h2>
          <p>
            The native shell reads the same canonical event and alignment labels as the web
            adapters.
          </p>
          <div className="taxonomy-grid">
            <div>
              <span className="meta-label">Event types</span>
              <ul className="pill-list">
                {snapshot?.eventTypes.map((entry) => (
                  <li key={entry}>{entry}</li>
                ))}
              </ul>
            </div>
            <div>
              <span className="meta-label">Alignment states</span>
              <ul className="pill-list">
                {snapshot?.alignmentStates.map((entry) => (
                  <li key={entry}>{entry}</li>
                ))}
              </ul>
            </div>
          </div>
        </article>
      </section>
    </main>
  );
}
