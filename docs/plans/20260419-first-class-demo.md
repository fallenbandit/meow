# First-Class Demo Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the current manual demo theater with a reproducible, single-command demo where the classifier + approval loop runs live, everything else is deterministic, and failure modes are caught before the audience sees them.

**Architecture:** Five layers working together: (1) fixture harness resets SQLite and seeds a parent/child/assignment in <10s; (2) Playwright drives a real Chrome profile with the extension loaded through three scripted navigation beats; (3) the classifier + backend + WebSocket approval round-trip run live and unmodified — this is the magic moment; (4) a `DEMO_MODE` circuit breaker injects deterministic classifications if Claude is slow or wrong, logged loudly; (5) preflight validation and a screen-recorded fallback protect against catastrophic failure.

**Tech Stack:** FastAPI + SQLite backend, Next.js 14 parent-web (upgraded to real PWA), WXT + MV3 Chromebook extension, Playwright for child orchestration, Make for entrypoints, Bash for preflight.

---

## Phase 0: Honesty fixes required for demo to be legit

The PWA claim and the auth hole both need to be fixed *before* you can demo without lying.

### Task 0.1: Make parent-web an actual installable PWA

**Files:**
- Create: `parent-web/public/manifest.webmanifest`
- Create: `parent-web/public/icons/icon-192.png`, `icon-512.png`
- Create: `parent-web/app/sw.ts` (service worker source)
- Modify: `parent-web/app/layout.tsx` (add manifest link + SW registration)
- Modify: `parent-web/next.config.mjs` (SW build step)

**Step 1: Write the failing test**

Add `parent-web/tests/pwa.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

test("parent-web exposes a valid PWA manifest", async ({ page }) => {
  const res = await page.goto("http://localhost:3000/manifest.webmanifest");
  expect(res?.status()).toBe(200);
  const json = await res!.json();
  expect(json.name).toBeTruthy();
  expect(json.start_url).toBe("/");
  expect(json.display).toMatch(/standalone|fullscreen/);
  expect(json.icons?.length).toBeGreaterThanOrEqual(2);
});

test("service worker registers on load", async ({ page }) => {
  await page.goto("http://localhost:3000/");
  const registered = await page.evaluate(
    async () => !!(await navigator.serviceWorker.getRegistration())
  );
  expect(registered).toBe(true);
});
```

**Step 2: Run and verify it fails**

Run: `cd parent-web && npx playwright test tests/pwa.spec.ts`
Expected: FAIL — no manifest served.

**Step 3: Write manifest + SW**

`parent-web/public/manifest.webmanifest`:
```json
{
  "name": "MentorOS Parent",
  "short_name": "MentorOS",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#0b0f14",
  "theme_color": "#0b0f14",
  "icons": [
    { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png" },
    { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png" }
  ]
}
```

`parent-web/app/sw.ts` (minimal — cache shell, pass-through for API):
```ts
self.addEventListener("install", (e: any) => e.waitUntil(self.skipWaiting()));
self.addEventListener("activate", (e: any) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e: any) => {
  const url = new URL(e.request.url);
  if (url.pathname.startsWith("/api") || url.pathname.startsWith("/ws")) return;
  e.respondWith(
    caches.open("shell-v1").then(async (c) => {
      const cached = await c.match(e.request);
      if (cached) return cached;
      const res = await fetch(e.request);
      if (res.ok && e.request.method === "GET") c.put(e.request, res.clone());
      return res;
    })
  );
});
```

Register in `parent-web/app/layout.tsx`:
```tsx
<Script id="sw-reg" strategy="afterInteractive">
{`if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");`}
</Script>
```

**Step 4: Run tests, verify pass.**

Run: `cd parent-web && npx playwright test tests/pwa.spec.ts`
Expected: PASS

**Step 5: Commit**

```bash
git add parent-web/public/manifest.webmanifest parent-web/public/icons parent-web/app/sw.ts parent-web/app/layout.tsx parent-web/next.config.mjs parent-web/tests/pwa.spec.ts
git commit -m "feat(parent-web): make installable PWA with manifest and service worker"
```

---

### Task 0.2: Demo-mode auth so we're not showing an unauthed product

**Files:**
- Modify: `backend/backend/api/router.py` (add auth dependency)
- Create: `backend/backend/auth/demo.py`
- Modify: `backend/backend/settings.py` (DEMO_MODE, DEMO_PARENT_TOKEN)
- Test: `backend/tests/test_auth.py`

**Step 1: Failing test** in `backend/tests/test_auth.py`:
```python
def test_demo_token_gates_parent_endpoints(client):
    r = client.get("/api/v1/approvals")
    assert r.status_code == 401
    r = client.get("/api/v1/approvals",
                   headers={"Authorization": "Bearer demo-parent-001"})
    assert r.status_code == 200
```

**Step 2: Run, verify fail.**

Run: `cd backend && uv run pytest tests/test_auth.py -v`
Expected: FAIL

**Step 3: Implement** `backend/backend/auth/demo.py`:
```python
from fastapi import Header, HTTPException
from ..settings import settings

def require_parent(authorization: str | None = Header(None)) -> str:
    if not settings.demo_mode:
        raise HTTPException(501, "Real auth not implemented")
    if authorization != f"Bearer {settings.demo_parent_token}":
        raise HTTPException(401, "Invalid token")
    return "demo-parent"
```

Apply as `Depends(require_parent)` on `/approvals`, `/sessions`, `/summaries` routes in `router.py`.

**Step 4: Run, verify pass.**

Run: `cd backend && uv run pytest tests/test_auth.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/backend/auth backend/backend/api/router.py backend/backend/settings.py backend/tests/test_auth.py
git commit -m "feat(backend): gate parent endpoints behind demo token"
```

---

## Phase 1: Deterministic fixtures

### Task 1.1: Seed script as a Python module, not a curl side-effect

**Files:**
- Create: `backend/backend/demo/seed.py`
- Create: `backend/backend/demo/__init__.py`
- Create: `backend/backend/demo/fixtures/geometry_assignment.json`
- Create: `backend/backend/demo/seed_cli.py`
- Test: `backend/tests/test_seed.py`

**Step 1: Failing test** in `backend/tests/test_seed.py`:
```python
import pytest
from backend.demo.seed import seed_demo_state

@pytest.mark.asyncio
async def test_seed_is_idempotent(db):
    r1 = await seed_demo_state(db)
    r2 = await seed_demo_state(db)
    assert r1.parent_id == r2.parent_id
    assert r1.child_id == r2.child_id
    assert r1.assignment_id == r2.assignment_id
    assert r1.session_id == r2.session_id
```

**Step 2: Run, verify fail.**

Run: `cd backend && uv run pytest tests/test_seed.py -v`
Expected: FAIL

**Step 3: Implement** `backend/backend/demo/seed.py`:
```python
from dataclasses import dataclass
from .fixtures import load_assignment

@dataclass
class SeedResult:
    parent_id: str
    child_id: str
    assignment_id: str
    session_id: str

async def seed_demo_state(db) -> SeedResult:
    parent = await db.upsert_parent(id="demo-parent-001", name="Alex Demo")
    child  = await db.upsert_child(id="demo-child-001", name="Sam Demo", parent_id=parent.id)
    a = await db.upsert_assignment(
        id="demo-asn-001",
        child_id=child.id,
        **load_assignment("geometry_assignment.json"),
    )
    s = await db.upsert_session(id="demo-sess-001", child_id=child.id, assignment_id=a.id)
    return SeedResult(parent.id, child.id, a.id, s.id)
```

Fixture JSON holds the assignment description **plus the three URLs** used in Playwright (on-task, drift, shortcut) so the classifier has real context. `seed_cli.py` exposes `python -m backend.demo.seed_cli` for Makefile use.

**Step 4: Run, verify pass.**

Run: `cd backend && uv run pytest tests/test_seed.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/backend/demo backend/tests/test_seed.py
git commit -m "feat(backend): idempotent demo seed module with fixtures"
```

---

### Task 1.2: `make demo-reset` — one command, idempotent, <10s

**Files:**
- Modify: `Makefile`
- Create: `scripts/demo/reset.sh`
- Create: `scripts/demo/up.sh`
- Create: `scripts/demo/down.sh`

**Step 1: Add** to `Makefile`:
```make
demo-reset:
	@bash scripts/demo/reset.sh

demo-up: demo-reset
	@bash scripts/demo/up.sh

demo-down:
	@bash scripts/demo/down.sh
```

**Step 2: Create** `scripts/demo/reset.sh`:
```bash
#!/usr/bin/env bash
set -euo pipefail
echo "→ stopping demo services"
./scripts/demo/down.sh || true
echo "→ wiping SQLite"
rm -f backend/.data/demo.db
echo "→ running migrations"
(cd backend && uv run alembic upgrade head)
echo "→ seeding fixtures"
(cd backend && uv run python -m backend.demo.seed_cli)
echo "✓ reset complete"
echo "  Parent URL:      http://localhost:3000 (token: demo-parent-001)"
echo "  Backend health:  http://localhost:8000/health"
echo "  Child script:    make demo-child"
```

`up.sh` launches backend + parent-web + static demo server via a single `trap`-protected process group. `down.sh` kills by pidfile written in `up.sh`.

**Step 3: Test manually.**

Run: `make demo-reset && make demo-reset`
Expected: both runs succeed, second is idempotent.

**Step 4: Commit**

```bash
git add Makefile scripts/demo
git commit -m "feat(demo): make demo-reset target with idempotent fixture harness"
```

---

### Task 1.3: `/health` that tells you if the demo will work

**Files:**
- Modify: `backend/backend/api/router.py`
- Create: `backend/backend/services/pings.py`
- Test: `backend/tests/test_health.py`

**Step 1: Failing test:**
```python
def test_health_reports_all_subsystems(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    for key in ("db", "claude", "ws_ready", "demo_mode", "classifier_latency_ms"):
        assert key in body
```

**Step 2: Run, verify fail.**

Run: `cd backend && uv run pytest tests/test_health.py -v`
Expected: FAIL

**Step 3: Implement:**
```python
@router.get("/health")
async def health():
    db_ok = await ping_db()
    claude_ok, latency = await ping_claude_cheap()
    return {
        "db": db_ok,
        "claude": claude_ok,
        "classifier_latency_ms": latency,
        "ws_ready": ws_manager.ready,
        "demo_mode": settings.demo_mode,
    }
```

`ping_claude_cheap` sends a 1-token prompt to Haiku 4.5 with `max_tokens=1` and caches the result for 30s.

**Step 4: Run, verify pass.**

Run: `cd backend && uv run pytest tests/test_health.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/backend/api/router.py backend/backend/services/pings.py backend/tests/test_health.py
git commit -m "feat(backend): /health reports db, claude, ws, latency"
```

---

## Phase 2: Scripted child via Playwright

### Task 2.1: Local HTML pages for the three beats

**Files:**
- Create: `demo/pages/on-task.html` (geometry worksheet, Khan-styled)
- Create: `demo/pages/drift.html` (YouTube-styled "top 10 gaming moments")
- Create: `demo/pages/shortcut.html` ("free math answers" styled page)
- Create: `demo/pages/server.py` (static server on :4100)

Why local pages: the classifier sees real DOM + screenshots without depending on youtube.com being reachable. Demo survives bad wifi.

**Step 1:** Write pages with realistic content (real text, real images via base64 or local assets).

**Step 2:** Static server:
```python
# demo/pages/server.py
from http.server import HTTPServer, SimpleHTTPRequestHandler
import os
os.chdir(os.path.dirname(__file__))
HTTPServer(("127.0.0.1", 4100), SimpleHTTPRequestHandler).serve_forever()
```

**Step 3: Smoke test:** `python demo/pages/server.py &` then `curl -fsS http://localhost:4100/on-task.html | grep -q "geometry"`.

**Step 4: Commit**

```bash
git add demo/pages
git commit -m "feat(demo): local HTML pages for three classifier beats"
```

---

### Task 2.2: Playwright choreography with real extension loaded

**Files:**
- Create: `demo/child/playwright.config.ts`
- Create: `demo/child/run.ts`
- Create: `demo/child/tests/beats.spec.ts`
- Modify: `package.json` (root or demo) to add Playwright dep

**Step 1: Failing test** `demo/child/tests/beats.spec.ts`:
```ts
import { test, expect } from "@playwright/test";
import { runDemoBeats, fetchRecentEvents } from "../run";

test("classifier sees three distinct states", async () => {
  await runDemoBeats();
  const events = await fetchRecentEvents();
  expect(events.map((e: any) => e.classification.state)).toEqual([
    "aligned", "drifting", "shortcut_seeking"
  ]);
});
```

**Step 2: Run, verify fail.**

Run: `cd demo/child && npx playwright test`
Expected: FAIL

**Step 3: Implement** `demo/child/run.ts`:
```ts
import { chromium } from "playwright";
import path from "path";

const EXT = path.resolve("student-extension/.output/chrome-mv3");
const PROFILE = path.resolve(".demo-profile");

export async function runDemoBeats() {
  const ctx = await chromium.launchPersistentContext(PROFILE, {
    headless: false,
    args: [
      `--disable-extensions-except=${EXT}`,
      `--load-extension=${EXT}`,
    ],
  });
  const page = await ctx.newPage();
  const beats = [
    { url: "http://localhost:4100/on-task.html",  dwell: 8500 },
    { url: "http://localhost:4100/drift.html",    dwell: 8500 },
    { url: "http://localhost:4100/shortcut.html", dwell: 8500 },
  ];
  for (const b of beats) {
    await page.goto(b.url);
    await page.waitForTimeout(b.dwell);
  }
  await ctx.close();
}

export async function fetchRecentEvents() {
  const r = await fetch("http://localhost:8000/api/v1/events?session=demo-sess-001", {
    headers: { Authorization: "Bearer demo-parent-001" },
  });
  return (await r.json()).events;
}
```

Dwell time (8500ms) matches `SAMPLE_THROTTLE_MS` (8s) + 500ms buffer so each beat triggers exactly one classification.

**Step 4: Run, verify pass.**

Run: `make demo-up && cd demo/child && npx playwright test`
Expected: PASS

**Step 5: Commit**

```bash
git add demo/child package.json
git commit -m "feat(demo): Playwright choreography drives extension through three beats"
```

---

### Task 2.3: `make demo-child` entrypoint

**Files:** Modify `Makefile`:
```make
demo-child:
	@cd student-extension && npm run build
	@cd demo/child && npx playwright test --reporter=line
```

Commit: `chore(demo): make demo-child target builds extension and runs beats`.

---

## Phase 3: Circuit breaker — DEMO_MODE classifier fallback

### Task 3.1: URL-keyed classification overrides

**Files:**
- Modify: `backend/backend/services/chromebook_classifier.py`
- Create: `backend/backend/demo/classifier_overrides.py`
- Test: `backend/tests/test_demo_overrides.py`

**Step 1: Failing test:**
```python
@pytest.mark.asyncio
async def test_demo_mode_overrides_on_known_url_timeout(settings):
    settings.demo_mode = True
    snap = ActivitySnapshot(url="http://localhost:4100/shortcut.html", ...)
    result = await classify_snapshot(snap, assignment, timeout=0.001)
    assert result.state == "shortcut_seeking"
    assert result.source == "demo_override"

@pytest.mark.asyncio
async def test_demo_mode_prefers_real_when_fast(settings):
    settings.demo_mode = True
    snap = ActivitySnapshot(url="http://localhost:4100/shortcut.html", ...)
    result = await classify_snapshot(snap, assignment, timeout=10.0)
    assert result.source == "claude"
```

**Step 2: Run, verify fail.**

**Step 3: Implement** — wrap existing classifier:
```python
async def classify_snapshot(snap, assignment, timeout=10.0):
    if settings.demo_mode:
        override = lookup_override(snap.url)
        if override:
            try:
                return await asyncio.wait_for(
                    _real_classify(snap, assignment), timeout=timeout
                )
            except (asyncio.TimeoutError, Exception) as e:
                log.warning("demo_override_fired", url=snap.url, reason=str(e))
                return override
    return await _real_classify(snap, assignment)
```

`lookup_override` maps the three demo URLs to expected classifications. **Crucially: tries the real classifier first**, only falls back on error/timeout. Log loudly so post-demo review reveals whether the real classifier held up.

**Step 4: Run, verify pass.**

**Step 5: Commit**

```bash
git add backend/backend/services/chromebook_classifier.py backend/backend/demo/classifier_overrides.py backend/tests/test_demo_overrides.py
git commit -m "feat(backend): DEMO_MODE circuit breaker with URL-keyed overrides"
```

---

### Task 3.2: Visible indicator when override fires

**Files:**
- Modify: `parent-web/app/dashboard/page.tsx`
- Modify: `parent-web/components/DemoBadge.tsx`

Show a subtle "⚠ demo-fallback active" badge when any event in the current session has `source=demo_override`. You want to know *during* the demo if you're on the fallback path.

**Step 1-5:** standard TDD cycle with a Playwright test that seeds an event with `source=demo_override` and asserts the badge renders.

Commit: `feat(parent-web): demo-fallback badge when overrides fire`.

---

## Phase 4: Preflight

### Task 4.1: `make demo-preflight`

**Files:**
- Create: `scripts/demo/preflight.sh`
- Modify: `Makefile`

`scripts/demo/preflight.sh` — each check has a timeout and clear ✓/✗ output:

1. Backend `/health` reachable, all subsystems green
2. `classifier_latency_ms < 3000`
3. parent-web reachable on :3000, `manifest.webmanifest` served
4. Static demo server on :4100 serving all three HTML files
5. Extension build exists at `student-extension/.output/chrome-mv3/manifest.json`
6. SQLite has seeded parent/child/assignment (query via backend, not direct DB read)
7. WebSocket connect round-trip under 500ms

Exit non-zero on any failure. Print exact remediation command (`→ run: make demo-reset`).

Commit: `feat(demo): preflight validates seven subsystems before showtime`.

---

### Task 4.2: Parent-web loading screen that calls `/health`

Until `db && claude && ws_ready`, render a "Warming up…" state with per-check indicators. Prevents the audience from seeing a half-booted dashboard.

Commit: `feat(parent-web): health-gated loading screen`.

---

## Phase 5: Recording + backup

### Task 5.1: `make demo-record`

**Files:**
- Create: `scripts/demo/record.sh` (ffmpeg screen capture wrapper)
- Create: `demo/recordings/.gitkeep`

Wraps a known-good run with `ffmpeg -f avfoundation` (macOS) screen capture, saves timestamped mp4 to `demo/recordings/`. Build a library; most recent is pitch backup.

Commit: `feat(demo): demo-record target for pitch backup video library`.

### Task 5.2: `demo/FALLBACK.md`

Presenter runbook: if live fails, which recording to play, what narration bridges the gap, what to say about why live failed ("we've run this 40 times — today's API hiccup is visible on our dashboard — here's yesterday's successful run").

Commit: `docs(demo): fallback runbook when live fails`.

---

## Phase 6: Polish

### Task 6.1: Presenter cheat sheet

`docs/demo-script/cheat-sheet.md` — one page:
- Pre-show (T-5min): `make demo-preflight`
- Show start: `make demo-up`, open parent-web on phone, open child window
- Three beats with expected classifier latency per beat
- Parent approval: expected WebSocket round-trip under 1s
- Failure → recording pivot script

Commit: `docs(demo): presenter cheat sheet`.

### Task 6.2: Reconcile `MENTOROS_IMPLEMENTATION_PLAN.md` with current reality

Per the earlier audit: docs describe a device-side Python agent that no longer exists. Before demo, update:
- `MENTOROS_IMPLEMENTATION_PLAN.md` lines 109–146
- `docs/architecture/overview.md`

to reflect backend-side classifier + extension architecture. Auditors will read these.

Commit: `docs: reconcile implementation plan with backend-side classifier reality`.

---

## Definition of done

- `make demo-reset && make demo-preflight && make demo-up && make demo-child` produces a clean live run end-to-end, on a fresh checkout, in under 90 seconds.
- Parent PWA is installable on an actual phone (Lighthouse PWA score ≥ 90).
- Three classifier beats fire on live Claude calls; `demo_override` did not activate.
- Recording backup exists and has been dry-run-played twice.
- `docs/demo-script/cheat-sheet.md` reviewed and walked through out loud.

---

## Risks called out

1. **MV3 extension unpacked-load flag brittleness.** Chrome sometimes disables unpacked extensions on profile restart. Mitigation: `scripts/demo/reset.sh` nukes `.demo-profile` to force fresh load.
2. **Claude latency spikes >3s kill the vibe.** Task 3.1 fallback exists for this, but the dashboard badge in Task 3.2 means you'll *know* if you're running degraded. Don't hide it.
3. **WebSocket through corporate wifi.** If demoing at a conference, test ws over the actual network 30 minutes before. Preflight catches this.
4. **SQLite locking under Playwright parallelism.** Seed script runs migrations serially; don't parallelize.

---

**Total estimate:** ~5 working days. Phase 0 (1.5d) is pure honesty debt — the PWA claim and auth bypass must be real before you demo. Phase 1-2 (2d) is the fixtures + child choreography. Phase 3-4 (1d) is the safety net. Phase 5-6 (0.5d) is polish.
