#!/usr/bin/env bash
#
# up.sh — bring the demo stack online (backend, parent-web, static pages).
#
# Writes child PIDs to .demo-pids so down.sh can stop them. Trap-protected so
# Ctrl+C cleanly kills everything spawned.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
BACKEND_DIR="${REPO_ROOT}/backend"
PARENT_WEB_DIR="${REPO_ROOT}/parent-web"
DEMO_PAGES_DIR="${REPO_ROOT}/demo/pages"
PID_FILE="${REPO_ROOT}/.demo-pids"
LOG_DIR="${REPO_ROOT}/.demo-logs"

mkdir -p "${LOG_DIR}"
: >"${PID_FILE}"

pids=()

log() {
    printf '[demo-up] %s\n' "$*"
}

fail() {
    printf '[demo-up] ERROR: %s\n' "$1" >&2
    if [ $# -ge 2 ]; then
        printf '[demo-up] -> %s\n' "$2" >&2
    fi
    cleanup
    exit 1
}

cleanup() {
    if [ ${#pids[@]} -eq 0 ]; then
        return
    fi
    log "stopping spawned processes"
    for pid in "${pids[@]}"; do
        if kill -0 "${pid}" 2>/dev/null; then
            kill "${pid}" 2>/dev/null || true
        fi
    done
}

trap cleanup INT TERM

record_pid() {
    local label="$1"
    local pid="$2"
    pids+=("${pid}")
    printf '%s %s\n' "${label}" "${pid}" >>"${PID_FILE}"
}

if [ ! -d "${BACKEND_DIR}" ]; then
    fail "backend directory not found at ${BACKEND_DIR}"
fi
if [ ! -d "${PARENT_WEB_DIR}" ]; then
    fail "parent-web directory not found at ${PARENT_WEB_DIR}"
fi

log "starting backend (uvicorn on :8000)"
(
    cd "${BACKEND_DIR}"
    exec uv run --extra dev uvicorn backend.main:app --host 127.0.0.1 --port 8000 \
        >"${LOG_DIR}/backend.log" 2>&1
) &
record_pid backend $!

log "starting parent-web (npm run dev on :3000)"
(
    cd "${PARENT_WEB_DIR}"
    exec npm run dev >"${LOG_DIR}/parent-web.log" 2>&1
) &
record_pid parent-web $!

if [ -d "${DEMO_PAGES_DIR}" ] && [ -f "${DEMO_PAGES_DIR}/server.py" ]; then
    log "starting static demo server on :4100"
    (
        cd "${REPO_ROOT}"
        exec python3 demo/pages/server.py >"${LOG_DIR}/demo-pages.log" 2>&1
    ) &
    record_pid demo-pages $!
else
    log "skipping static demo server (demo/pages/server.py not present yet)"
fi

log "services started. PIDs recorded in ${PID_FILE}"
log "logs in ${LOG_DIR}"
log "run 'make demo-down' to stop"
log "run 'make demo-preflight' after a few seconds to validate"

# Stay in the foreground so ctrl+c cleans up. If any child dies, exit.
wait -n
status=$?
cleanup
exit "${status}"
