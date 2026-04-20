# MentorOS Alpha — Implementation Plan (Initial POC / MVP)

## Purpose

This document defines the implementation plan for **MentorOS Alpha**, the initial desktop-based proof of concept and early MVP for assignment-aware supervised study sessions.

The goal is not to build a polished production system. The goal is to **get the behavioral loop running end to end**:

1. ingest assignment or approved learning context
2. watch the child's screen activity during a guided session
3. determine whether current activity is aligned with the task
4. detect shortcut-seeking behavior
5. intervene lightly on the child device
6. escalate exceptions to the parent
7. produce a session summary

This plan is intentionally optimized for **speed to validation**.

We are deliberately:
- accepting technical debt
- ignoring scale
- avoiding heavy optimization
- using cloud intelligence where it speeds up validation
- postponing hardening, cost work, and local inference until later

---

## Product objective

The initial product is **not** a tutor.

It is **not** a parental-control suite.

It is **not** a school operating system.

It is a narrow supervised-study product with one core promise:

> Given a known assignment or approved learning request, MentorOS Alpha keeps the child's screen activity meaningfully aligned with that task, intervenes when they drift or shortcut, and involves the parent only when needed.

That is the loop we need to prove.

---

## What success looks like

The initial implementation is successful if we can run a clean internal demo in which:

- a parent starts a guided study session
- the child works on a known assignment
- the system recognizes on-task activity
- the system recognizes drift
- the system recognizes shortcut-seeking
- the system renders a native intervention
- the system sends a parent approval request when the child goes beyond the allowed bounds
- the parent approves or denies from a simple interface
- the session ends with a summary that feels useful and credible

If that loop works, the product is real.

---

## Scope

## In scope for the initial POC / MVP

### Core loop
- parent starts a session
- assignment or learning request is defined
- child device enters guided study mode
- screen activity is monitored
- alignment is scored
- shortcut-seeking is detected
- interventions are rendered
- parent approval requests can be sent and resolved
- session summary is generated

### Platforms
- one desktop operating system first
- one parent-facing interface
- one internal demo scenario

### Interfaces
- native child-side study app
- simple parent dashboard / mobile-friendly approval surface
- local or lightweight cloud backend

---

## Out of scope for the initial POC / MVP

- custom hardware
- a full AI tutor
- curriculum generation
- generalized K-12 understanding
- teacher-facing workflow software
- automated grading
- full school integrations beyond minimal context ingestion
- long-term screenshot retention
- enterprise-scale device management
- multi-tenant architecture
- production security hardening beyond reasonable demo hygiene

---

## Product architecture

The system is split into four major parts:

1. **Child-side supervision surfaces**
   Two siblings that share one backend contract. The primary path is the **Chromebook student extension** (WXT + Manifest V3) that runs in the child's browser, captures tab context, calls the backend for classification, and renders the study banner and interventions in-page. The secondary path is the **Tauri 2 desktop shell** for non-Chromebook devices, which performs the equivalent capture and overlay work natively.

2. **Backend classifier**
   The assignment-aware classification loop runs server-side inside the backend. It imports the `local-agent` Python package as a library (not a device-side process) and exposes a `POST /chromebook/evaluate` endpoint plus a desktop-shell evaluation path. It combines local heuristics and cloud model classification for hard cases.

3. **Supervisor backend**
   Stores sessions, events, approvals, and summaries. Routes parent notifications and records decisions. Hosts the classifier above.

4. **Parent interface**
   Lets the parent approve or deny requests and view session summaries.

---

## Recommended stack

## Child device

### Chromebook path (primary)
- **WXT + TypeScript, Manifest V3**
- student companion extension installed in the child's Chrome profile
- in-page study banner, intervention overlays, and permission request dialog
- content script + service worker sample the active tab and post to the backend
- static MV3 declarativeNetRequest ruleset for obvious distracting domains, with session-scoped allow rules for assignment exceptions

### Non-Chromebook path
- **Tauri 2 + Rust + React**
- one native desktop app with a Rust watcher loop
- one system-tray or persistent background mode
- one top-level guided-study overlay window
- shared Rust domain core in `native/crates/mentoros-core/`

Why this split:
- Chromebooks are the dominant school device and don't permit arbitrary native apps
- Tauri covers everything else with a consistent backend contract
- classification logic stays in one place (the backend), so both surfaces see identical behaviour

### Capture + activity signals
Use a mix of:
- active tab URL, title, and visible text (extension) or active window title and screenshots (desktop shell)
- focused app name where available
- session context metadata
- optional text extraction from visible page content if practical

Do **not** rely only on a blind screenshot loop if cheap browser/app signals are available.

---

## Cloud / backend

### API server
- **FastAPI**
- session creation
- event ingestion
- approval endpoints
- summary generation
- parent notification routing

### Database
- **PostgreSQL**
- users
- child profiles
- assignments
- sessions
- events
- approvals
- summaries

### Notifications
- **Firebase Cloud Messaging** for push notifications
- fallback: web socket or email for internal demo if needed

---

## Classification / intelligence layer

### Initial POC / MVP
Use a multimodal API layer for:
- screenshot interpretation
- shortcut-seeking detection
- alignment classification
- suggestion generation for interventions

This is a **validation tool**, not the final moat.

### Long-term direction
Move more of the loop local over time:
- local classifiers
- deterministic rules
- browser/app signals
- NPU-accelerated inference

For the first version, speed matters more than architectural purity.

---

## Core product model

## 1. Assignment context

Every session must start with context.

A session can be anchored by either:
- a formal assignment
- a parent-approved learning request

### Assignment fields
- title
- subject
- description
- optional assignment text
- optional links
- optional allowed sources
- expected deliverable
- optional duration target

### Learning request fields
- child-entered topic
- parent-approved constraints
- allowed sources
- optional time limit

This context becomes the source of truth for the session.

---

## 2. Alignment engine

The alignment engine is the heart of the MVP.

Its job is to answer one question repeatedly:

> Is the child's current screen activity meaningfully related to the active assignment or approved learning request?

### Initial output states
- `on_task`
- `plausibly_related`
- `off_task`
- `shortcut_seeking`
- `needs_parent_approval`

### Initial scoring philosophy
The engine does not need deep educational reasoning.
It needs reliable mismatch detection.

### Signals used
- screen content
- assignment keyword overlap
- known allowed resources
- suspicious search phrasing
- abrupt context changes
- focus changes to unrelated windows or domains

---

## 3. Shortcut-seeking detector

This needs to exist as a first-class subsystem, even in the POC.

The first version should detect obvious patterns like:
- "what is the answer to"
- "solve this for me"
- "worksheet answers"
- "chatgpt solve this"
- copy/paste from answer-bank domains
- repeated transitions from assignment doc to direct-answer query

This detector should be simple, explicit, and conservative.

We do not need perfect recall.
We need a few clear wins that make the demo legible.

---

## 4. Intervention engine

Interventions should be lightweight.

The first version should support a very small library:

### Type A — gentle redirect
"This looks unrelated to your assignment."

### Type B — explanation-first redirect
"Try this approved explainer before looking for the answer."

### Type C — effort prompt
"Show your work before searching again."

### Type D — permission gate
"This is outside your current study session. Request permission?"

### Type E — parent escalation
"Your parent needs to approve this."

The intervention engine should:
- choose a message
- render it quickly
- log the event
- optionally trigger a parent request

Do **not** build a tutor chat in this phase.

---

## 5. Parent approval loop

This is a core feature, not an extra.

When the child attempts something outside the current session bounds, they should be able to request permission.

### Example request types
- open unrelated site
- watch unrelated video
- use an unapproved AI tool
- broaden scope of research
- switch to a new learning topic

### Parent actions
- approve once
- approve for this session
- approve with guidance
- deny
- deny with explanation
- optional time-limited approval

### Optional screenshot behavior
For the internal demo, include an optional screenshot with the request if it improves clarity.

If included:
- show only the most recent relevant screenshot
- delete it immediately after the parent decision
- do not persist it in long-term storage

---

## 6. Session summary

The parent-facing summary should be concise and practical.

A good summary includes:
- total session length
- estimated aligned time
- number of drift events
- number of shortcut attempts
- number of approvals requested
- whether the session was completed
- one short narrative summary

Example:
> 34-minute geometry session. Billy stayed aligned most of the time, drifted twice to unrelated content, was redirected once from direct-answer seeking, requested one exception, and finished the worksheet.

That is enough.

---

## End-to-end user flows

## Flow 1 — Standard homework session

### Parent
1. Open parent dashboard
2. Select child
3. Create session
4. Enter assignment title and optional details
5. Add approved resources if needed
6. Start session

### Child
1. Device enters guided study mode
2. Assignment appears in session banner
3. Child works
4. System monitors activity
5. If drift occurs, system intervenes
6. If exception is needed, child requests approval
7. Session ends
8. Parent sees summary

---

## Flow 2 — Freeform approved learning

### Child
1. Opens study app
2. Requests: "I want to learn about turtles."
3. Request is sent to parent

### Parent
1. Sees request
2. Approves with optional constraints
3. Session starts under approved topic context

### System
1. Treats approved topic as session context
2. Scores alignment against that topic
3. Intervenes if child drifts outside the approved bounds

---

## Flow 3 — Shortcut-seeking interception

1. Child is in active geometry session
2. Child opens direct-answer query
3. System flags shortcut-seeking
4. Overlay appears with intervention
5. Event is logged
6. Parent may receive milestone or struggle notification depending on configuration

---

## Internal demo scenario

For the first internal demo, hardcode one relatable golden path:

### Demo assignment
- subject: geometry
- topic: pythagorean theorem
- deliverable: worksheet in Google Docs

### Golden path
1. child opens worksheet
2. system stays silent
3. child opens relevant explainer
4. system treats it as plausibly related
5. child opens unrelated content
6. system warns
7. child asks an AI tool for the direct answer
8. system intercepts
9. overlay suggests approved explainer
10. parent gets a push notification
11. session ends with summary

This is the demo we should optimize for first.

---

## Technical implementation plan

## Phase 0 — Design freeze (2–3 days)

### Deliverables
- product language freeze
- event taxonomy freeze
- one golden path demo script
- static wireframes for:
  - parent dashboard
  - child overlay
  - approval request
  - session summary

### Decision goals
- choose initial operating system
- define screenshot cadence
- define local trigger rules
- define JSON contract between local agent and backend
- define intervention copy library

No coding should start before this is coherent.

---

## Phase 1 — Child surfaces shell (4–6 days)

### Goal
Prove that both child surfaces can sit on the child device, capture relevant state, and render interventions reliably.

### Build
- WXT + MV3 student extension (Chromebook path): popup, content-script banner, service-worker sampler, event logger
- Tauri 2 desktop shell (non-Chromebook path): persistent background mode, system tray, guided-study overlay window, active-window tracking, screenshot capture utility, local event logger

### Exit criteria
- extension banner and desktop overlay render above browser reliably
- tab/window changes are observable
- session state can be started and stopped from either surface
- both surfaces post events to the same backend contract

---

## Phase 2 — Backend classifier (4–6 days)

### Goal
Implement the basic assignment-aware classification loop inside the backend, consumed by both child surfaces.

### Build
- assignment context object loaded from the session
- rules engine (imported from the `local-agent` library package)
- cheap trigger checks before cloud calls
- activity snapshot packaging (tab URL/title/text from the extension, screenshot + window info from the desktop shell)
- model call wrapper
- parseable JSON response schema
- `POST /chromebook/evaluate` and the desktop-shell evaluation path, both returning the same contract

### Response schema
Use a strict JSON contract like:

```json
{
  "state": "on_task | plausibly_related | off_task | shortcut_seeking | needs_parent_approval",
  "confidence": 0.0,
  "suggested_intervention": "string",
  "trigger_parent_request": false
}
```

### Exit criteria
- backend can evaluate activity snapshots against assignment context
- can classify the golden path states
- can return structured interventions reliably to both the extension and the desktop shell

---

## Phase 3 — Supervisor backend (3–5 days)

### Goal
Create the minimum backend needed to route approvals and store sessions.

### Build
- FastAPI service
- Postgres schema
- session endpoints
- event ingest endpoint
- approval request endpoint
- summary generation endpoint
- FCM or fallback push channel

### Exit criteria
- backend stores sessions and events
- parent can receive a request
- parent decision can flow back to child device
- summary can be generated from logged events

---

## Phase 4 — Parent interface (3–5 days)

### Goal
Give the parent a clean surface for demo and early use.

### Build
- login or demo-auth stub
- list of active/past sessions
- approval inbox
- approve / deny flow
- optional note entry
- summary view

### Exit criteria
- parent can approve or deny a request quickly
- parent can see end-of-session summary
- interface is clean enough for internal demo

---

## Phase 5 — Hardcoded golden path demo (2–4 days)

### Goal
Make the internal demo stable and repeatable.

### Build
- scripted geometry assignment
- known relevant resources
- known shortcut-seeking example
- tuned intervention copy
- parent push flow
- canned summary quality checks

### Exit criteria
- one full demo succeeds repeatedly
- failure cases are known
- fallback mock mode exists if the model is flaky live

---

## Phase 6 — Early MVP stabilization (1–2 weeks)

### Goal
Make the POC usable beyond one demo.

### Build
- manual assignment entry flow
- freeform learning request flow
- more robust event logging
- summary improvements
- better retry / timeout handling
- local caching of recent classifications
- basic config for screenshot cadence and thresholds

### Exit criteria
- can run multiple sessions
- can handle more than one assignment type
- can recover from model/API hiccups without collapsing the session

---

## Repo / service layout

Suggested structure:

```text
mentoros-alpha/
  native/
    apps/
      desktop-shell/
    crates/
      mentoros-core/
  local-agent/
    classifiers/
    rules/
    prompts/
    model_client/
    event_pipeline/
  backend/
    api/
    models/
    notifications/
    summaries/
  parent-web/
    dashboard/
    approvals/
    summaries/
  docs/
    architecture/
    prompts/
    demo-script/
```

---

## Data model

## Core entities

### Parent
- id
- name
- email
- device_token

### Child
- id
- name
- grade_band
- parent_id

### Assignment
- id
- title
- subject
- description
- allowed_resources
- due_date
- source_type

### Session
- id
- child_id
- assignment_id
- started_at
- ended_at
- status

### Event
- id
- session_id
- timestamp
- event_type
- screen_context
- active_window_title
- state
- confidence

### Intervention
- id
- session_id
- event_id
- intervention_type
- message
- shown_at

### ApprovalRequest
- id
- session_id
- requested_target
- child_reason
- screenshot_ref_temporary
- status
- parent_response
- created_at
- resolved_at

### Summary
- id
- session_id
- aligned_minutes
- drift_count
- shortcut_count
- approval_count
- narrative

---

## Event taxonomy

Initial event types:
- `session_started`
- `session_ended`
- `window_changed`
- `screenshot_captured`
- `alignment_scored`
- `drift_detected`
- `shortcut_detected`
- `intervention_rendered`
- `approval_requested`
- `approval_granted`
- `approval_denied`
- `summary_generated`

Keep this small.

---

## Prompting / model policy

The model should be used for narrow classification, not open-ended reasoning.

The prompt should always include:
- assignment context
- allowed resources
- current screen content
- expected output schema
- instruction to avoid moral language
- instruction to classify only observable evidence

The model should **not** be asked to:
- psychoanalyze the child
- generate curriculum
- pretend certainty where there is ambiguity

This matters for both quality and product philosophy.

---

## Demo safety / reliability strategy

For internal demo quality, the system should support three modes:

### Mode 1 — live
Real screenshots, real model calls, real notifications.

### Mode 2 — semi-mocked
Real UI and backend, but selected classifications can be forced for known demo steps.

### Mode 3 — fully mocked
Complete fallback if network or model behavior becomes unreliable.

This is mandatory.
Never trust a live demo without a fallback.

---

## Risks

## Product risk
The system may feel too much like surveillance if the overlays or summaries are heavy-handed.

### Mitigation
- keep interventions light
- keep summaries practical
- avoid constant alerts
- avoid storing raw screenshots

## Technical risk
Screenshot-only interpretation may be too slow or too brittle.

### Mitigation
- use local triggers before expensive calls
- support cached and mocked responses
- keep a narrow demo path

## UX risk
The child experience may feel punitive.

### Mitigation
- use neutral language
- offer permission requests
- prefer redirect over accusation

## Scope risk
The team may drift into building a tutor, school system, or full parental-control suite.

### Mitigation
- enforce scope boundaries
- keep the product loop narrow
- reject feature work that does not improve assignment alignment

---

## Milestones

## Milestone 1
Desktop watcher works locally.

## Milestone 2
Assignment-aware classification loop returns structured states.

## Milestone 3
Overlay interventions appear at the right moments.

## Milestone 4
Parent request flow works end to end.

## Milestone 5
Session summary feels credible.

## Milestone 6
Golden path demo works repeatedly.

---

## Team responsibilities

## Product / founder
- freeze narrative
- define event states
- define intervention copy
- define demo scenario
- decide scope boundaries

## Child-surface engineer
- WXT + MV3 student extension (Chromebook path)
- Tauri 2 desktop shell (non-Chromebook path)
- banner and intervention rendering
- tab/window capture
- local event emission to the backend

## Backend engineer
- API
- session and event storage
- approvals
- notification routing
- summary endpoints

## Agent / ML engineer
- model prompt
- screenshot packaging
- state classification
- shortcut detection logic
- fallback strategy

## Frontend engineer
- parent dashboard
- approval UI
- session summary UI

One person may cover multiple roles in the POC.

---

## Recommended implementation order

1. freeze golden path
2. build child surfaces (student extension + Tauri desktop shell)
3. build mocked overlay triggers
4. build backend and parent approvals
5. connect live backend-side evaluation
6. tune prompt and event logic
7. add summary generation
8. rehearse demo
9. only then broaden scope

That is the shortest path to something real.

---

## What we should deliberately fake

To move faster, we should fake:
- full classroom integrations
- robust teacher workflows
- deep educational understanding
- generalized "learn anything" intelligence
- polished mobile apps
- production-grade analytics
- local NPU inference

The POC is allowed to be a stitched system as long as the behavior loop is real.

---

## Transition from POC to MVP

After the internal demo works, the next engineering move is not "add more AI."

It is:
- reduce fragility
- move some logic local
- reduce model calls
- improve determinism
- make assignment entry easier
- make the parent loop smoother

The product gets better by becoming more reliable before it becomes more ambitious.

---

## Final implementation thesis

Build the smallest system that can make this statement true:

> A parent can start a supervised homework session, the child can work naturally, the system can tell when they drift or shortcut, the system can intervene without feeling punitive, and the parent only gets involved when approval is actually needed.

If we can make that true in one believable internal demo, MentorOS Alpha is alive.
