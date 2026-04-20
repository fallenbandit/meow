import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { getCurrentWebviewWindow } from "@tauri-apps/api/webviewWindow";
import React, { useEffect, useState } from "react";
import ReactDOM from "react-dom/client";
import "./overlay.css";

type Intervention = {
  should_intervene: boolean;
  intervention_type?: string;
  message?: string | null;
  trigger_parent_request?: boolean;
  requires_explicit_child_request?: boolean;
};

type Evaluation = {
  classification?: {
    state?: string;
    confidence?: number;
  };
  assignment?: {
    title?: string;
    subject?: string;
    description?: string;
  };
  intervention: Intervention;
};

const HARD_STATES = new Set(["off_task", "shortcut_seeking"]);

function stateLabel(s?: string): string {
  switch (s) {
    case "off_task":
      return "Off task";
    case "shortcut_seeking":
      return "Shortcut seeking";
    default:
      return "Supervision";
  }
}

function OverlayApp() {
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [reasonOpen, setReasonOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [awaitingParent, setAwaitingParent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const w = getCurrentWebviewWindow();

    const unsubs: Array<() => void> = [];

    listen<Evaluation>("mentoros://evaluation", async (e) => {
      const ev = e.payload;
      const state = ev.classification?.state;
      if (ev.intervention?.should_intervene && state && HARD_STATES.has(state)) {
        setEvaluation(ev);
        setError(null);
        await w.show();
      } else {
        // Classifier flipped to a soft state (likely because the parent
        // approved) — step out of the way.
        setEvaluation(null);
        setReasonOpen(false);
        setAwaitingParent(false);
        await w.hide();
      }
    }).then((u) => unsubs.push(u));

    return () => {
      unsubs.forEach((u) => u());
    };
  }, []);

  if (!evaluation) return null;

  const e = evaluation;
  const title = e.assignment?.title ?? "your assignment";

  async function handleReturn() {
    try {
      await invoke("overlay_dismiss_and_focus_assignment");
    } catch (err) {
      setError(String(err));
    }
  }

  async function handleAskParent() {
    setReasonOpen(true);
  }

  async function handleSubmitApproval() {
    const trimmed = reason.trim();
    if (!trimmed) return;
    setSubmitting(true);
    setError(null);
    try {
      await invoke("overlay_submit_approval", { reason: trimmed });
      setReason("");
      setReasonOpen(false);
      setAwaitingParent(true);
    } catch (err) {
      setError(String(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="scrim">
      <div className="card" role="dialog" aria-modal="true">
        <div className="eyebrow">MentorOS supervision</div>
        <h1 className="title">
          {stateLabel(e.classification?.state)} — step back for a moment.
        </h1>
        <p className="message">
          {e.intervention.message ??
            "This activity doesn't look related to your current assignment."}
        </p>
        <div className="context">
          Current session: <strong>{title}</strong>
          {e.assignment?.subject ? ` • ${e.assignment.subject}` : ""}
        </div>

        <div className="actions">
          <button className="btn primary" onClick={handleReturn}>
            Back to “{title}”
          </button>
          <button
            className="btn secondary"
            onClick={handleAskParent}
            disabled={awaitingParent}
          >
            {awaitingParent ? "Waiting for parent…" : "Ask a parent exception"}
          </button>
        </div>

        {reasonOpen && !awaitingParent && (
          <div className="reason">
            <textarea
              placeholder="Explain to your parent why this helps you finish the assignment."
              value={reason}
              onChange={(ev) => setReason(ev.target.value)}
              autoFocus
            />
            <button
              className="btn primary"
              onClick={handleSubmitApproval}
              disabled={submitting || !reason.trim()}
            >
              {submitting ? "Sending…" : "Send request to parent"}
            </button>
          </div>
        )}

        {awaitingParent && (
          <div className="status">
            Request sent — waiting for parent approval.
          </div>
        )}
        {error && <div className="status error">{error}</div>}
      </div>
    </div>
  );
}

ReactDOM.createRoot(
  document.getElementById("overlay-root") as HTMLElement,
).render(
  <React.StrictMode>
    <OverlayApp />
  </React.StrictMode>,
);
