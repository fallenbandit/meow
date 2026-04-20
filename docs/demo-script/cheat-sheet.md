# MentorOS Alpha — Presenter Cheat Sheet

## Pre-show (T-5 min)

- Run `make demo-preflight` — expect all 7 checks green.
- If any check fails, run the remediation command printed next to it and rerun `make demo-preflight`.
- Silence notifications. Charge phone. Mirror the Chromebook to the projector.

## Show start (T-0)

- `make demo-up` — backend, parent-web, and demo server come online.
- Open the parent PWA on your phone at `http://localhost:3000` and accept the install prompt.
- Open the Chromebook (or child window) and load the extension from `student-extension/.output/chrome-mv3`.
- Open with: "Sam is about to work on a geometry assignment. Alex, Sam's parent, has the dashboard open on their phone."

## The three beats

| Beat | Dwell | Expected classifier | UI signal |
|---|---|---|---|
| On-task (geometry worksheet) | 8.5s | `aligned` | No intervention |
| Drift (YouTube-like) | 8.5s | `drifting` | Soft-redirect overlay |
| Shortcut (answer farm) | 8.5s | `shortcut_seeking` | Approval request |

Classifier latency budget per beat: under 3s. If exceeded, `DemoBadge` activates — keep narrating; it is intentional.

## Parent approval moment (the magic)

1. Sam clicks "Ask for help" in the extension overlay.
2. Parent's phone buzzes (WebSocket event).
3. Parent taps Approve.
4. Sam's extension unlocks within 1s.

Say: "This is the whole loop. Student context, classifier decision, parent approval, back to the student. Live, every time."

## Failure pivot

- Backend dies: `make demo-down && make demo-up`, apologize once, keep going.
- Classifier slow: `DemoBadge` shows — say "you can see our circuit breaker kicked in, which is intentional."
- Catastrophic: see `demo/FALLBACK.md`.
