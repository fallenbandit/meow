#!/usr/bin/env bash
#
# down.sh — stop processes started by up.sh and clean up the PID file.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
PID_FILE="${REPO_ROOT}/.demo-pids"

log() {
    printf '[demo-down] %s\n' "$*"
}

if [ ! -f "${PID_FILE}" ]; then
    log "no ${PID_FILE} found; nothing to stop"
    exit 0
fi

stopped=0
while read -r label pid; do
    if [ -z "${label:-}" ] || [ -z "${pid:-}" ]; then
        continue
    fi
    if kill -0 "${pid}" 2>/dev/null; then
        log "stopping ${label} (pid ${pid})"
        kill "${pid}" 2>/dev/null || true
        stopped=$((stopped + 1))
    else
        log "${label} (pid ${pid}) already stopped"
    fi
done <"${PID_FILE}"

# Give processes a moment to exit cleanly, then escalate to KILL.
sleep 1
while read -r label pid; do
    if [ -z "${label:-}" ] || [ -z "${pid:-}" ]; then
        continue
    fi
    if kill -0 "${pid}" 2>/dev/null; then
        log "force-killing ${label} (pid ${pid})"
        kill -9 "${pid}" 2>/dev/null || true
    fi
done <"${PID_FILE}"

rm -f "${PID_FILE}"
log "stopped ${stopped} process(es)"
