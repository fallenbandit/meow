# Desktop Runtime Migration Design

## Summary

This document defines the native desktop runtime path around a Tauri 2 desktop shell backed by a shared Rust core.

The implementation strategy is incremental:

1. create the shared Rust domain core
2. add the Tauri desktop shell against the Rust core
3. move platform adapters and capture/runtime hooks into native implementations

Prerequisite ADRs:

- [ADR-0001: Desktop Runtime Architecture](/Users/kevin/git/skool/BEN/docs/adr/ADR-0001-desktop-runtime-architecture.md)

## Existing Codebase Analysis

Current desktop runtime ownership:
- [local-agent/local_agent/model_client/schemas.py](/Users/kevin/git/skool/BEN/local-agent/local_agent/model_client/schemas.py:1)
  - assignment context and alignment contracts
- [native/apps/desktop-shell/src-tauri/src/shell.rs](/Users/kevin/git/skool/BEN/native/apps/desktop-shell/src-tauri/src/shell.rs:1)
  - shell state, lifecycle commands, window behavior
- [native/apps/desktop-shell/src-tauri/src/tray.rs](/Users/kevin/git/skool/BEN/native/apps/desktop-shell/src-tauri/src/tray.rs:1)
  - tray lifecycle and visibility controls

Current backend integration points:

- [backend/backend/api/events.py](/Users/kevin/git/skool/BEN/backend/backend/api/events.py:1)
- [backend/backend/api/approvals.py](/Users/kevin/git/skool/BEN/backend/backend/api/approvals.py:1)
- [backend/backend/api/sessions.py](/Users/kevin/git/skool/BEN/backend/backend/api/sessions.py:1)
- [backend/backend/api/chromebook.py](/Users/kevin/git/skool/BEN/backend/backend/api/chromebook.py:1)

Current child runtime split:

- Chromebook path is already adapter-shaped in `student-extension/`
- desktop path now has a Tauri shell, Rust watcher loop, backend API adapter, and optional screenshot capture through the shared evaluation contract

## Target Architecture

```mermaid
flowchart TD
    UI[Tauri Desktop UI]
    Commands[Tauri Commands]
    Adapter[Desktop Platform Adapter]
    Core[mentoros-core]
    Backend[Backend API]
    OS[OS Capture / Window / Overlay]

    UI --> Commands
    Commands --> Core
    Commands --> Adapter
    Adapter --> OS
    Commands --> Backend
    Adapter --> Core
```

## Change Impact Map

```yaml
Change Impact Map:
  Change Target: Desktop runtime architecture
  Direct Impact:
    - native/apps/desktop-shell/
    - docs/
    - new native workspace
  Indirect Impact:
    - event semantics alignment
    - approval workflow handoff
    - backend adapter expectations
  No Ripple Effect:
    - parent-web/ UI contracts
    - backend DB schema
    - student-extension/ runtime shell
```

## Interface Change Matrix

```yaml
Interface Change Matrix:
  Existing:
    - Rust session state machine
    - Rust shell command surface
    - Python alignment/domain schemas
  New:
    - Tauri desktop shell
    - Rust session event model
    - Rust assignment/alignment contracts
  Conversion Required: Yes
  Compatibility Method:
    - preserve current backend-facing taxonomy and field names
    - preserve current alignment state vocabulary
    - port backend and capture adapters directly into the Tauri runtime
```

## Shared Core Boundaries

The first Rust core slice owns:

- `SessionState`
- legal session transitions
- `EventType`
- `SessionEvent`
- `AlignmentState`
- `ClassificationResult`
- `AssignmentContext`
- `ActivitySnapshot`

The core does not yet own:

- OS capture
- tray/menu rendering
- overlay windows
- websocket IO
- direct LLM clients

## Technical Dependencies and Constraints

Required order:

1. define the shared Rust contracts
2. validate them with Rust unit tests
3. add the Tauri shell against those contracts
4. port platform adapters

Constraints:

- the current top-level repo workflows must remain green
- backend event names and alignment state strings cannot drift
- capture should degrade gracefully when desktop permissions are not available

## Implementation Approach

Hybrid vertical/horizontal migration:

- horizontal first for domain contracts
- vertical later for desktop runtime features

Phase 1:

- create a Rust workspace for native runtime work
- implement `mentoros-core`
- port session and event domain logic from Python

Phase 2:

- scaffold the Tauri desktop shell
- expose domain snapshot and session lifecycle commands

Phase 3:

- port backend client, watcher loop, and approval/websocket plumbing

Phase 4:

- harden macOS capture adapter first
- add Windows/Linux adapters behind the same trait boundary

## Acceptance Criteria

- a Rust workspace exists in the repo and builds cleanly
- the first shared-core crate has unit tests for session transitions and event construction
- the migrated core preserves current session states and event taxonomy names
- the repo contains explicit ADR/design/work plan documentation for the migration
- no existing repo verification commands regress

## E2E Verification Procedures

For the first slice:

1. run `cargo test` in the new native workspace
2. confirm session transition tests cover valid and invalid paths
3. confirm emitted event types match the current backend taxonomy
4. confirm current repo `make lint` and `make test` remain unaffected

For later integration points:

1. desktop shell binds to a live session
2. runtime submits focused-window evaluations through the existing backend contract
3. screenshot capture is attached when desktop permissions allow it
4. approval requests reach the existing backend

## Agreement Checklist

- one product core, not two unrelated child products
- Tauri 2 is the desktop shell direction
- Rust is the shared child-side core direction
- OS-native capture remains adapter-specific
- the Python desktop proof of concept is retired
