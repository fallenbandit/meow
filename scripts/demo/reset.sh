#!/usr/bin/env bash
#
# reset.sh — wipe demo SQLite, run migrations, seed demo data.
#
# Idempotent: safe to run repeatedly. Exits non-zero with a remediation hint
# on failure.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
BACKEND_DIR="${REPO_ROOT}/backend"
DB_PATH="${BACKEND_DIR}/mentoros.db"

log() {
    printf '[demo-reset] %s\n' "$*"
}

fail() {
    printf '[demo-reset] ERROR: %s\n' "$1" >&2
    if [ $# -ge 2 ]; then
        printf '[demo-reset] -> %s\n' "$2" >&2
    fi
    exit 1
}

if [ ! -d "${BACKEND_DIR}" ]; then
    fail "backend directory not found at ${BACKEND_DIR}" \
         "run this script from inside the repo worktree"
fi

log "wiping SQLite at ${DB_PATH}"
mkdir -p "$(dirname "${DB_PATH}")"
rm -f "${DB_PATH}" "${DB_PATH}-journal" "${DB_PATH}-wal" "${DB_PATH}-shm"

log "running alembic upgrade head"
(
    cd "${BACKEND_DIR}"
    uv run --extra dev alembic upgrade head
) || fail "alembic migration failed" \
         "check backend/alembic.ini and ensure 'uv sync --extra dev' ran in backend/"

log "seeding demo data via backend.demo.seed_cli"
(
    cd "${BACKEND_DIR}"
    uv run --extra dev python -m backend.demo.seed_cli
) || fail "seed_cli failed" \
         "ensure seed module exists (see docs/plans/20260419-first-class-demo.md, unit #4)"

log "reset complete"
cat <<'EOF'

URLs (after `make demo-up`):
  backend API       http://localhost:8000
  parent PWA        http://localhost:3000
  static pages      http://localhost:4100/on-task.html
                    http://localhost:4100/drift.html
                    http://localhost:4100/shortcut.html
EOF
