# ADR-0001: Desktop Runtime Architecture

- Status: Accepted
- Date: 2026-04-19

## Context

MentorOS now has two child-side runtime directions:

- `student-extension/` for Chromebook and Chrome MV3
- `native/apps/desktop-shell/` for the native desktop runtime

The retired desktop proof of concept bundled session lifecycle, event emission,
overlay rendering, assignment fetching, local-agent orchestration, and websocket
handling into one Python shell. That architecture was acceptable for a proof of
concept, but it is not the right long-term runtime shape if we want:

- one shared product core across Chromebook and desktop
- native desktop adapters for macOS, Windows, and Linux
- a modern desktop shell with stronger packaging and OS integration
- a clean boundary between product logic and platform-specific observation/capture

This change introduces both an external dependency shift and an architecture change:

- Python/Qt-first desktop shell to Tauri 2 + Rust-first desktop shell
- ad hoc desktop-owned domain logic to a shared Rust core

## Decision

We will migrate the desktop runtime to:

- `Tauri 2` for the desktop shell and window/tray lifecycle
- `Rust` for the shared child-side domain core
- native per-OS capture/observation adapters behind the Rust core

We will keep one shared product model across child runtimes:

- assignment context
- session state machine
- event taxonomy
- alignment state and classification contracts
- intervention policy inputs/outputs
- approval workflow contracts

We will explicitly separate that from platform adapters:

- Chromebook adapter: MV3 extension + browser runtime
- Desktop adapter: native runtime + OS capture/runtime hooks

## Options Considered

### 1. Keep a Python/Qt desktop runtime

Pros:

- minimal migration cost from the original proof of concept
- Qt has strong media/capture primitives

Cons:

- keeps core product logic embedded in a Python/macOS shell
- weak alignment with the new Chromebook architecture
- less attractive long-term packaging and maintainability story
- harder to define a clean shared domain layer for future adapters

### 2. Use Electron for the new desktop runtime

Pros:

- mature ecosystem
- familiar web stack
- easy UI reuse

Cons:

- heavier runtime than needed
- native capture still needs OS-specific work
- weaker fit for a security- and systems-heavy supervisor app

### 3. Use Tauri 2 + Rust core

Pros:

- modern native shell with strong desktop primitives
- Rust is a good home for shared domain and adapter boundaries
- leaner runtime than Electron
- clean migration path from Python core logic to explicit contracts

Cons:

- introduces a new Rust/Tauri toolchain
- requires deliberate adapter design for macOS/Windows/Linux capture
- front-end shell needs to be rebuilt

### 4. Use Qt 6 in C++ as the strategic runtime

Pros:

- excellent fit for capture-heavy native desktop applications
- strong cross-platform native APIs
- mature windowing/media stack

Cons:

- heavier native stack and licensing considerations
- less aligned with the existing web/PWA direction
- steeper overall repo migration than Tauri 2 + Rust

## Rationale

`Tauri 2 + Rust core` is the best compromise between:

- native desktop capability
- shared-core discipline
- modern packaging/runtime expectations
- long-term maintainability across both browser and native child runtimes

The key principle is:

same product architecture, different runtime adapters

We are not building two unrelated products. We are building one product model with multiple runtime implementations.

## Architecture Impact

The old Python desktop client is retired. The Tauri shell and shared Rust core are now the source of truth for the native path.

New target shape:

```mermaid
flowchart LR
    Core[Shared Rust Core]
    Policy[Shared Policy and Contracts]
    Desktop[Tauri Desktop Adapter]
    Chrome[MV3 Chromebook Adapter]
    OS[macOS / Windows / Linux Capture Adapters]

    Core --> Policy
    Core --> Desktop
    Core --> Chrome
    Desktop --> OS
```

Key rules:

- no ChromeOS assumptions in the shared core
- no OS capture primitives in the shared core
- the shared core owns state, contracts, and event semantics
- adapters own observation, rendering, and permission/capture specifics

## Implementation Guidelines

- Port domain logic first, not UI first
- Introduce the Rust core before porting overlays or capture
- Use OS-native capture primitives per platform instead of forcing one abstraction too early
- Treat `student-extension/` and the new desktop runtime as adapters over the same event/alignment model

## Consequences

Positive:

- clearer long-term architecture
- stronger cross-platform desktop story
- shared child-side domain model with explicit boundaries
- lower coupling between UI shell and product logic

Negative:

- temporary adapter incompleteness while capture and backend integrations are ported
- more upfront design and scaffolding work
- need to maintain interoperability with current backend and web contracts

## Follow-On Documents

- [desktop-runtime-migration-design.md](/Users/kevin/git/skool/BEN/docs/design/desktop-runtime-migration-design.md)
- [20260419-desktop-runtime-migration.md](/Users/kevin/git/skool/BEN/docs/plans/20260419-desktop-runtime-migration.md)
