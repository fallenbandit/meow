# MentorOS Alpha Documentation

## Contents

### Architecture
- [System Overview](architecture/overview.md) — Component diagram, tech stack, design decisions
- [Data Flow](architecture/data-flow.md) — End-to-end behavioral loop sequence
- [API Contracts](architecture/api-contracts.md) — Full REST API documentation

### Architecture Decisions
- [ADR-0001 Desktop Runtime Architecture](adr/ADR-0001-desktop-runtime-architecture.md) — Tauri 2 + Rust core decision for the native runtime

### Design
- [Desktop Runtime Migration Design](design/desktop-runtime-migration-design.md) — Incremental migration plan from PySide to Tauri

### Plans
- [Desktop Runtime Migration Plan](plans/20260419-desktop-runtime-migration.md) — Phase-by-phase work plan

### Demo
- [Golden Path Demo](demo-script/golden-path.md) — Step-by-step internal demo script
- [Demo Setup](demo-script/demo-setup.md) — How to set up and run the demo
- [Seed Data](demo-script/seed-data.json) — Demo data (parent, child, geometry assignment)

### Prompts
- [Alignment Prompt](prompts/alignment-prompt.md) — Screenshot classification prompt with examples
- [Shortcut Detection Prompt](prompts/shortcut-prompt.md) — Direct-answer detection prompt
- [Prompt Design Notes](prompts/prompt-design-notes.md) — Philosophy and calibration guidance

### Intervention Copy
- [Intervention Library](intervention-copy/library.md) — All intervention messages (Types A-E) with variants
