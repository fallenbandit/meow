# Desktop Runtime Migration Work Plan

## Scope

Make the Tauri desktop runtime the only native path and move it toward live session binding, watcher-driven evaluation, and OS-native capture.

## Phase Structure

```mermaid
flowchart LR
    P1[Phase 1 Foundation]
    P2[Phase 2 Desktop Shell]
    P3[Phase 3 Integration]
    P4[Phase 4 QA]

    P1 --> P2 --> P3 --> P4
```

## Task Dependencies

```mermaid
flowchart TD
    ADR[ADR + Design + Plan]
    Core[Shared Rust Core]
    Shell[Tauri Desktop Shell]
    Adapters[Backend + OS Adapters]
    QA[Verification]

    ADR --> Core
    Core --> Shell
    Shell --> Adapters
    Adapters --> QA
```

## Phase 1: Foundation Implementation

- [x] Add ADR, design doc, and work plan
- [x] Create native Rust workspace
- [x] Implement `mentoros-core`
- [x] Port session state machine
- [x] Port event taxonomy model
- [x] Port alignment/assignment contracts
- [x] Add Rust unit tests

## Phase 2: Core Feature Implementation

- [x] Scaffold Tauri desktop app
- [x] Expose core lifecycle commands
- [x] Render a minimal native shell against core state
- [x] Establish tray/window model

## Phase 3: Integration Implementation

- [x] Add backend API adapter
- [ ] Add websocket adapter
- [ ] Add approval request flow
- [x] Add macOS capture adapter first
- [ ] Add Windows/Linux adapter interfaces

## Phase 4: Quality Assurance

- [x] Run `cargo test` in the native workspace
- [x] Run repo `make lint`
- [x] Run repo `make test`
- [x] Verify session transition coverage
- [x] Verify event taxonomy parity
- [x] Verify no current runtime regressions

## E2E Verification Procedures

Copied from design doc:

1. run `cargo test` in the new native workspace
2. confirm session transition tests cover valid and invalid paths
3. confirm emitted event types match the current backend taxonomy
4. confirm current repo `make lint` and `make test` remain unaffected

Later integration checks:

1. desktop shell binds to a live session
2. runtime evaluates focused windows against the existing backend contract
3. screenshot capture can be attached to ambiguous evaluations
4. approval requests reach the existing backend
