# MentorOS Alpha

Assignment-aware supervised study sessions for families.

## Architecture

MentorOS Alpha consists of six components:

| Component | Directory | Description |
|---|---|---|
| **Desktop Shell** | `native/apps/desktop-shell/` | Tauri 2 + React desktop runtime with a Rust watcher loop, backend adapter, and native shell state |
| **Local Agent** | `local-agent/` | Python library used by the backend to score alignment and detect shortcuts (imported by `backend/backend/services/chromebook_classifier.py`, not a device-side process) |
| **Backend** | `backend/` | FastAPI server for session management, parent approval routing, and data persistence |
| **Parent Web** | `parent-web/` | Next.js parent dashboard, PWA-ready (installable manifest + service worker land in the first-class-demo plan) |
| **Student Extension** | `student-extension/` | WXT + TypeScript MV3 extension for Chromebook/Chrome supervision, interventions, and approval requests |
| **Native Core** | `native/` | Shared Rust domain layer for the next desktop runtime and future cross-platform adapters |

## Prerequisites

- Python 3.11+
- Node.js 18+
- npm
- Rust toolchain (`cargo`, `rustfmt`)

## Quick Start

```bash
# 1. Copy environment variables
cp .env.example .env
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Edit .env and set MENTOROS_ANTHROPIC_API_KEY if you want live model calls

# 2. Install all components
make install

# 3. Start the backend
make run-backend

# 4. In a separate terminal, start the parent dashboard
make run-web
```

Run `make help` to see all available targets.

## Native Desktop Path

The native desktop migration is now split cleanly:

- `native/crates/mentoros-core/` holds the shared Rust session, event, and alignment domain
- `native/apps/desktop-shell/` holds the Tauri 2 desktop shell, Rust watcher loop, active-session binding, and desktop-to-backend evaluation flow

Run the new shell with `make run-desktop-shell`, or build-check it with
`cd native/apps/desktop-shell && npm run check`.

## Chromebook Path

For Chromebook support, MentorOS now has a split web stack:

- `parent-web/` is the parent-facing Next.js app (PWA-ready; full install manifest + service worker tracked in the first-class-demo plan)
- `student-extension/` is the Chromebook/Chrome student companion extension

Build the extension with `cd student-extension && npm run build`, then load
`student-extension/.output/chrome-mv3` from `chrome://extensions`. The popup
discovers live sessions from the backend, binds to the selected session, and
starts backend-driven tab evaluation. The extension also ships a static MV3 DNR
ruleset for obvious distracting domains and applies session-scoped allow rules
for assignment exceptions.

## Project Structure

```
.
├── backend/          # FastAPI server
├── local-agent/      # Python library imported by the backend classifier
├── parent-web/       # Next.js parent dashboard
├── student-extension/ # WXT + TypeScript Chromebook extension
├── native/           # Rust workspace for shared native/runtime core
├── shared/           # Reserved for future shared schemas
├── docs/             # Documentation
├── Makefile           # Top-level build targets
├── docker-compose.yml # PostgreSQL (future)
└── .env.example       # Environment variable reference
```

## Documentation

See `docs/` for architecture decisions, migration design docs, API specs, and development guides.
