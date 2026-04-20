# Demo Setup Guide

## Prerequisites

- Python 3.11+
- Node.js 18+
- npm
- macOS (for the current desktop shell build)

## 1. Clone and Configure

```bash
git clone <repo-url>
cd mentoros-alpha

# Copy environment template
cp .env.example .env

# Set your Anthropic API key (required for live classification)
# Edit .env and set MENTOROS_ANTHROPIC_API_KEY=sk-ant-...
```

## 2. Create Virtual Environment

```bash
# Using uv (recommended)
uv venv .venv --python 3.13
source .venv/bin/activate

# Or using venv
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Install All Components

```bash
# Install backend
cd backend && python -m pip install -e ".[dev]" && cd ..

# Install local agent
cd local-agent && python -m pip install -e ".[dev]" && cd ..

# Install desktop shell
cd native/apps/desktop-shell && npm ci && cd ../../..

# Install parent web
cd parent-web && npm ci && cd ..
```

Or use the Makefile: `make install`

## 4. Start Backend

```bash
cd backend && python -m backend.main
# Server starts on http://localhost:8000
```

## 5. Seed Demo Data

In a new terminal:
```bash
curl -X POST http://localhost:8000/api/v1/seed
```

This creates:
- Parent: "Demo Parent" (parent@mentoros.demo)
- Child: "Billy" (middle_school)
- Assignment: "Pythagorean Theorem Worksheet" (Geometry)

## 6. Start Parent Web Dashboard

In a new terminal:
```bash
cd parent-web && npm run dev
# Dashboard opens on http://localhost:3000
```

## 7. Start Desktop Shell

In a new terminal:
```bash
cd native/apps/desktop-shell && npm run tauri:dev
```

Note: macOS may prompt for Screen Recording permission. Grant it for full functionality.

## 8. Run the Demo

Follow [golden-path.md](golden-path.md) for the step-by-step demo script.

## Mock Mode

To run without Claude API calls (deterministic responses):
```bash
export MENTOROS_MOCK_MODE=true
cd local-agent && python -m local_agent.main --demo --mock
```

## Troubleshooting

### Backend won't start
- Check that port 8000 is not in use: `lsof -i :8000`
- Verify Python 3.11+: `python --version`

### Desktop shell shows no overlay
- Grant Screen Recording permission: System Settings → Privacy & Security → Screen Recording
- Grant Accessibility permission for window tracking

### Parent web shows empty state
- Make sure backend is running on port 8000
- Run seed endpoint: `curl -X POST http://localhost:8000/api/v1/seed`

### Classification seems wrong
- Check `MENTOROS_MOCK_MODE` is not set for live mode
- Check `MENTOROS_ANTHROPIC_API_KEY` is set correctly
- Try `--mock` flag for deterministic testing
