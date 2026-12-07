#!/bin/bash
# Pasang faster-whisper sekali di dalam tools/whisper-venv (tidak menyentuh sistem).
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p tools/whisper-cache

PY_BIN="$(command -v python3.12 || command -v python3)"
if [ -x "$ROOT/tools/whisper-venv/bin/python" ] && "$ROOT/tools/whisper-venv/bin/python" -c "import faster_whisper" 2>/dev/null; then
  echo "SIAP: faster-whisper sudah terpasang di tools/whisper-venv"
  exit 0
fi

"$PY_BIN" -m venv "$ROOT/tools/whisper-venv"
"$ROOT/tools/whisper-venv/bin/pip" install --no-cache-dir --only-binary=:all: faster-whisper
echo "SIAP: faster-whisper terpasang di tools/whisper-venv"
