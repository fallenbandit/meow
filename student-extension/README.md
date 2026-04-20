# MentorOS Student Extension

Chromebook-first student supervisor for MentorOS Alpha.

This extension is now built as a typed `WXT + TypeScript` MV3 app and uses the
backend's Chromebook evaluation endpoint instead of a hardcoded local heuristic
loop. The goal is to make the Chromebook path a first-class product surface,
not a side prototype.

## What it does now

- Discovers active sessions from the backend and lets the student bind the
  extension to one of them
- Pulls assignment context from that live session
- Ships a static `declarativeNetRequest` blocklist for obvious off-task domains
  and applies session-scoped allow rules for assignment exceptions
- Samples the active tab on both a 30-second alarm loop and faster tab/focus
  change triggers
- Calls `POST /api/v1/chromebook/evaluate` so the backend can run the same
  pre-filter and Claude-backed logic used by the local agent where configured
- Shows live intervention state in the popup and an in-page content overlay
- Lets the student request parent approval directly from the overlay when the
  current intervention requires it

## Current limitations

- This is still browser-centric, so it only sees regular web tabs rather than
  the whole device
- Restricted surfaces like `chrome://` pages remain unavailable to content
  scripts and monitoring
- Screenshot capture and richer overlay parity with the native client are still
  future work
- The 30-second MV3 alarm minimum still exists, but tab and window events now
  trigger extra samples between alarm ticks

## DNR fast pass

The extension now packages a generated DNR ruleset at
`public/dnr/off-task-rules.json`. That ruleset is built from the same generated
domain catalog used by the shared local-agent fast-pass, plus a few MentorOS
overrides for high-confidence distractors like `youtube.com` and
`coolmathgames.com`.

At runtime, the background worker also installs session-scoped `allow` rules
for any domains listed in the bound assignment's `allowed_resources`, so
assignment-specific exceptions still work even when the static blocklist is on.

## Local workflow

1. Start the backend:

```bash
cd /Users/kevin/git/skool/BEN
source .venv/bin/activate
make run-backend
```

2. Build the extension:

```bash
cd /Users/kevin/git/skool/BEN/student-extension
npm ci
npm run build
```

3. In Chrome or on a Chromebook:

- Open `chrome://extensions`
- Enable `Developer mode`
- Click `Load unpacked`
- Select `/Users/kevin/git/skool/BEN/student-extension/.output/chrome-mv3`

4. Open the popup:

- confirm the backend URL
- refresh sessions
- choose an active session
- start monitoring

## Product direction

- Add richer intervention surfaces and stronger approval UX
- Add screenshot/tab capture where permissions and policy allow it
- Add managed deployment guidance for Google Admin
- Fold more of the local-agent classification context into the Chromebook path
