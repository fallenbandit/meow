#!/usr/bin/env bash
#
# record.sh — capture a MentorOS demo run using ffmpeg (macOS).
#
# Usage: scripts/demo/record.sh
#
# Writes a timestamped mp4 to demo/recordings/. Produces a 3-second
# audible countdown before capture begins so the presenter can get
# into position. Stops cleanly on SIGINT (Ctrl-C).

set -euo pipefail

# Resolve repo root relative to this script so the command works from
# anywhere the presenter invokes it.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
RECORDINGS_DIR="${REPO_ROOT}/demo/recordings"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "record.sh currently supports macOS only (requires ffmpeg avfoundation)." >&2
  echo "On Linux, swap to: ffmpeg -f x11grab -i :0.0 ..." >&2
  exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg not found. Install via: brew install ffmpeg" >&2
  exit 1
fi

mkdir -p "${RECORDINGS_DIR}"

TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
OUTPUT="${RECORDINGS_DIR}/demo-${TIMESTAMP}.mp4"

# Audible beep; prefer the macOS Tink sound, fall back to the terminal bell.
beep() {
  if command -v afplay >/dev/null 2>&1 && [[ -f /System/Library/Sounds/Tink.aiff ]]; then
    afplay /System/Library/Sounds/Tink.aiff >/dev/null 2>&1 &
  else
    printf '\a'
  fi
}

echo "Recording to: ${OUTPUT}"
echo "Starting in..."
for i in 3 2 1; do
  echo "  ${i}"
  beep
  sleep 1
done
echo "  GO"
beep

FFMPEG_PID=""
stop_recording() {
  if [[ -n "${FFMPEG_PID}" ]] && kill -0 "${FFMPEG_PID}" 2>/dev/null; then
    # SIGINT gives ffmpeg a chance to write a clean moov atom so the mp4
    # is playable instead of truncated.
    kill -INT "${FFMPEG_PID}" 2>/dev/null || true
    wait "${FFMPEG_PID}" 2>/dev/null || true
  fi
  echo ""
  echo "Saved: ${OUTPUT}"
}
trap stop_recording INT TERM EXIT

# -f avfoundation -i "1" picks the default screen device on macOS.
# -r 30 keeps file size sane; -pix_fmt yuv420p ensures broad playback.
ffmpeg \
  -y \
  -hide_banner \
  -loglevel warning \
  -f avfoundation \
  -framerate 30 \
  -i "1" \
  -vcodec libx264 \
  -preset veryfast \
  -pix_fmt yuv420p \
  "${OUTPUT}" &
FFMPEG_PID=$!

echo "Recording... press Ctrl-C to stop."
wait "${FFMPEG_PID}"
