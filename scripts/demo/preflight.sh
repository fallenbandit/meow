#!/usr/bin/env bash
#
# preflight.sh — validate the seven subsystems required for the live demo.
#
# Each check prints a clear OK or FAIL line. Script exits non-zero if any
# check fails, with a remediation hint.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
PARENT_WEB_URL="${PARENT_WEB_URL:-http://localhost:3000}"
STATIC_PAGES_URL="${STATIC_PAGES_URL:-http://localhost:4100}"
DEMO_PARENT_TOKEN="${DEMO_PARENT_TOKEN:-demo-parent-001}"
EXT_MANIFEST="${REPO_ROOT}/student-extension/.output/chrome-mv3/manifest.json"

OK_MARK="[ OK ]"
FAIL_MARK="[FAIL]"

failures=0

pass() {
    printf '%s %s\n' "${OK_MARK}" "$*"
}

fail() {
    printf '%s %s\n' "${FAIL_MARK}" "$*" >&2
    failures=$((failures + 1))
}

hint() {
    printf '       -> %s\n' "$*" >&2
}

require_cmd() {
    local cmd="$1"
    if ! command -v "${cmd}" >/dev/null 2>&1; then
        fail "required command not found: ${cmd}"
        hint "install ${cmd} and re-run"
        return 1
    fi
}

require_cmd curl || { exit 1; }
require_cmd python3 || require_cmd python || { exit 1; }

PY=python3
if ! command -v python3 >/dev/null 2>&1; then
    PY=python
fi

# -----------------------------------------------------------------------------
# Check 1: backend /health reports db, claude, ws_ready all true
# -----------------------------------------------------------------------------
health_body="$(curl -fsS --max-time 5 "${BACKEND_URL}/health" 2>/dev/null || true)"
if [ -z "${health_body}" ]; then
    fail "backend /health unreachable at ${BACKEND_URL}/health"
    hint "run: make demo-up"
else
    if "${PY}" - "${health_body}" <<'PYEOF'
import json
import sys

body = sys.argv[1]
try:
    data = json.loads(body)
except json.JSONDecodeError:
    sys.exit(2)

required = ("db", "claude", "ws_ready")
missing = [k for k in required if k not in data]
if missing:
    sys.exit(3)
if not all(bool(data[k]) for k in required):
    sys.exit(4)
sys.exit(0)
PYEOF
    then
        pass "backend /health: db && claude && ws_ready"
    else
        fail "backend /health returned unhealthy JSON"
        hint "response: ${health_body}"
        hint "run: make demo-reset && make demo-up"
    fi
fi

# -----------------------------------------------------------------------------
# Check 2: classifier_latency_ms < 3000 in /health
# -----------------------------------------------------------------------------
if [ -n "${health_body}" ]; then
    if latency_ms="$("${PY}" - "${health_body}" <<'PYEOF'
import json
import sys

try:
    data = json.loads(sys.argv[1])
except json.JSONDecodeError:
    sys.exit(2)

value = data.get("classifier_latency_ms")
if value is None:
    sys.exit(3)
try:
    value = float(value)
except (TypeError, ValueError):
    sys.exit(4)
print(value)
sys.exit(0)
PYEOF
    )"; then
        latency_int="${latency_ms%.*}"
        if [ "${latency_int}" -lt 3000 ]; then
            pass "classifier_latency_ms=${latency_ms} (< 3000)"
        else
            fail "classifier_latency_ms=${latency_ms} (>= 3000)"
            hint "check Claude API key / network; see backend/.env"
        fi
    else
        fail "classifier_latency_ms missing from /health"
        hint "backend /health must include classifier_latency_ms"
    fi
fi

# -----------------------------------------------------------------------------
# Check 3: parent-web /manifest.webmanifest returns 200 and name == MentorOS Parent
# -----------------------------------------------------------------------------
manifest_body="$(curl -fsS --max-time 5 "${PARENT_WEB_URL}/manifest.webmanifest" 2>/dev/null || true)"
if [ -z "${manifest_body}" ]; then
    fail "parent-web manifest unreachable at ${PARENT_WEB_URL}/manifest.webmanifest"
    hint "run: cd parent-web && npm run dev"
else
    if "${PY}" - "${manifest_body}" <<'PYEOF'
import json
import sys

try:
    data = json.loads(sys.argv[1])
except json.JSONDecodeError:
    sys.exit(2)
if data.get("name") != "MentorOS Parent":
    sys.exit(3)
sys.exit(0)
PYEOF
    then
        pass "parent-web manifest.webmanifest OK (name == MentorOS Parent)"
    else
        fail "parent-web manifest name != 'MentorOS Parent'"
        hint "check parent-web public/manifest.webmanifest"
    fi
fi

# -----------------------------------------------------------------------------
# Check 4: static demo server serves all three pages
# -----------------------------------------------------------------------------
for page in on-task drift shortcut; do
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 \
        "${STATIC_PAGES_URL}/${page}.html" || echo "000")"
    if [ "${code}" = "200" ]; then
        pass "static page ${page}.html -> 200"
    else
        fail "static page ${page}.html returned ${code}"
        hint "run: python demo/pages/server.py"
    fi
done

# -----------------------------------------------------------------------------
# Check 5: extension build exists
# -----------------------------------------------------------------------------
if [ -f "${EXT_MANIFEST}" ]; then
    pass "extension build present: ${EXT_MANIFEST}"
else
    fail "extension build missing at ${EXT_MANIFEST}"
    hint "run: cd student-extension && npm run build"
fi

# -----------------------------------------------------------------------------
# Check 6: seeded demo parent reachable via backend
# -----------------------------------------------------------------------------
parent_endpoint="${BACKEND_URL}/api/v1/parents/${DEMO_PARENT_TOKEN}"
parent_code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 \
    -H "Authorization: Bearer ${DEMO_PARENT_TOKEN}" \
    "${parent_endpoint}" || echo "000")"
if [ "${parent_code}" = "200" ]; then
    pass "seeded parent endpoint -> 200 (${DEMO_PARENT_TOKEN})"
else
    fail "seeded parent endpoint returned ${parent_code}"
    hint "run: make demo-reset"
fi

# -----------------------------------------------------------------------------
# Check 7: WebSocket round-trip under 500ms (fallback to TCP connect)
# -----------------------------------------------------------------------------
read -r ws_host ws_port < <("${PY}" - "${BACKEND_URL}" <<'PYEOF'
import sys
from urllib.parse import urlparse

parsed = urlparse(sys.argv[1])
host = parsed.hostname or "localhost"
port = parsed.port or (443 if parsed.scheme == "https" else 80)
print(host, port)
PYEOF
)

ws_result="$(
    "${PY}" - "${ws_host}" "${ws_port}" "${BACKEND_URL}" <<'PYEOF' 2>/dev/null || true
import socket
import sys
import time
from urllib.parse import urlparse

host = sys.argv[1]
port = int(sys.argv[2])
base = sys.argv[3]

scheme = "wss" if urlparse(base).scheme == "https" else "ws"
url = f"{scheme}://{host}:{port}/ws/demo-preflight"

start = time.perf_counter()

try:
    import websockets  # type: ignore
    import asyncio

    async def go():
        async with websockets.connect(url, open_timeout=2, close_timeout=2) as ws:
            await ws.send("ping")
        return (time.perf_counter() - start) * 1000.0

    elapsed = asyncio.run(go())
    print(f"WS {elapsed:.1f}")
    sys.exit(0)
except Exception:
    pass

# Fallback: plain TCP connect timing.
try:
    start = time.perf_counter()
    with socket.create_connection((host, port), timeout=2):
        pass
    elapsed = (time.perf_counter() - start) * 1000.0
    print(f"TCP {elapsed:.1f}")
    sys.exit(0)
except OSError:
    sys.exit(1)
PYEOF
)"

if [ -z "${ws_result}" ]; then
    fail "WebSocket / TCP connect to ${ws_host}:${ws_port} failed"
    hint "run: make demo-up"
else
    mode="${ws_result%% *}"
    elapsed="${ws_result##* }"
    elapsed_int="${elapsed%.*}"
    if [ "${elapsed_int}" -lt 500 ]; then
        pass "${mode} round-trip ${elapsed}ms (< 500)"
    else
        fail "${mode} round-trip ${elapsed}ms (>= 500)"
        hint "backend is slow or under load; restart with make demo-down && make demo-up"
    fi
fi

# -----------------------------------------------------------------------------
# Summary
# -----------------------------------------------------------------------------
printf '\n'
if [ "${failures}" -eq 0 ]; then
    printf 'preflight: all checks passed\n'
    exit 0
fi

printf 'preflight: %d check(s) failed\n' "${failures}" >&2
printf ' -> run: make demo-reset && make demo-up, then re-run make demo-preflight\n' >&2
exit 1
