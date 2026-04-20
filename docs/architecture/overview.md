# System Architecture Overview

## Component Diagram

```mermaid
graph TB
    subgraph "Child Device"
        SE[Student Extension<br/>WXT + MV3]
        DS[Desktop Shell<br/>Tauri 2 + Rust]
    end

    subgraph "Cloud"
        BE[Backend API<br/>FastAPI + SQLite]
        LA[Classifier<br/>local-agent library]
        Claude[Claude API<br/>Anthropic]
    end

    subgraph "Parent Device"
        PW[Parent Web<br/>Next.js, PWA-ready]
    end

    SE -->|Tab snapshots, events| BE
    DS -->|Screenshots, window info, events| BE
    BE --> LA
    LA -->|Activity snapshots| Claude
    Claude -->|Classification results| LA
    LA -->|Classification + intervention| BE
    BE -->|Classification + approval results| SE
    BE -->|Classification + approval results| DS
    BE -->|Session data, approvals| PW
    PW -->|Approve/Deny| BE
    BE -->|WebSocket notifications| PW
```

## Components

### Student Extension (`student-extension/`)
- **Technology**: WXT + TypeScript, Manifest V3
- **Role**: Primary child-side surface for Chromebook and Chrome profiles
- **Responsibilities**:
  - Popup that discovers live sessions from the backend and binds to one
  - Content script that samples the active tab URL, title, and visible text
  - Service worker that posts snapshots to `POST /chromebook/evaluate` and emits session events
  - In-page study banner, intervention overlays, and permission request dialog
  - Static MV3 declarativeNetRequest ruleset for distracting domains, with session-scoped allow rules for assignment exceptions

### Desktop Shell (`native/apps/desktop-shell/`)
- **Technology**: Tauri 2 + Rust + React
- **Role**: Non-Chromebook child-side surface (macOS, Windows, Linux)
- **Responsibilities**:
  - System tray app with persistent background mode
  - Window lifecycle and close-to-tray behavior
  - Desktop-native overlay surface for interventions
  - Rust watcher, capture, and backend adapter loop
  - Event generation and backend communication via the same classification contract as the extension

### Backend API (`backend/`)
- **Technology**: FastAPI + SQLAlchemy + SQLite (aiosqlite)
- **Role**: Central data store, routing layer, and classification host
- **Responsibilities**:
  - Session lifecycle management (create, start, end)
  - Event ingestion and storage
  - Approval request routing (child → parent)
  - Classification via the `local-agent` library (see below), exposed through `POST /chromebook/evaluate` and the desktop-shell evaluation path
  - Summary generation from session events
  - WebSocket notifications to parent dashboard
  - Demo data seeding

### Local Agent Library (`local-agent/`)
- **Technology**: Python package imported by the backend (see `backend/backend/services/chromebook_classifier.py`)
- **Role**: Classification and detection pipeline, called server-side — **not a process on the child device**
- **Responsibilities**:
  - Two-stage classification: cheap local rules first, then Claude API
  - Alignment scoring (on_task, plausibly_related, off_task, etc.)
  - Shortcut-seeking detection (keyword patterns, answer-farm domains)
  - Intervention selection (maps classification to intervention type)
  - Mock mode for demo/testing without API calls

### Parent Web (`parent-web/`)
- **Technology**: Next.js 14 + TypeScript + Tailwind CSS + shadcn/ui, PWA-ready
- **Role**: Parent-facing interface
- **Responsibilities**:
  - Session creation and monitoring
  - Approval inbox (approve/deny with optional guidance)
  - Session summary viewing
  - Real-time updates via WebSocket

## Technology Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| Student Extension | WXT + MV3 + TypeScript | Primary child surface; only option on managed Chromebooks |
| Desktop Shell | Tauri 2 + Rust | Native shell, tray support, clear adapter boundaries for non-Chromebook devices |
| Classifier | Python + Anthropic SDK (backend-hosted `local-agent` library) | Fast prototyping, direct Claude API access, one copy of the logic for both child surfaces |
| Backend | FastAPI + SQLite | Async Python, zero-config database, fast to build |
| Parent Web | Next.js + TypeScript | App Router, SSR, mobile-responsive, rich component ecosystem |
| AI Classification | Claude API (multimodal) | Best-in-class vision for screenshot interpretation |

## Key Design Decisions

1. **Backend-side classification** — The `local-agent` Python package runs inside the backend process, not on the child device. Both the student extension and the desktop shell call the same evaluation endpoint, so classification logic has one implementation and one deployment target.

2. **Two-stage classification** — Cheap local rules (keyword matching, domain lists, app name) filter obvious cases before making expensive Claude API calls. This reduces cost and latency.

3. **SQLite for POC** — Zero setup, single-file database, good enough for single-user demo. SQLAlchemy abstraction means migrating to PostgreSQL later requires only a connection string change.

4. **Tauri 2 + Rust over Electron** — Native shell behavior without a heavyweight runtime, and a better home for long-lived capture and watcher adapters.

5. **WebSocket for real-time** — Approval notifications need to reach the parent immediately. WebSocket connection from the parent dashboard to the backend provides this.

6. **Mock mode** — Every component supports running without real Claude API calls, enabling reliable demos and testing without API costs.
