#!/bin/bash
# Pasang alat render sekali per ruang kerja: Playwright, Chromium, dan FFmpeg (semua di folder ini).
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p tools && cd tools
[ -f package.json ] || npm init -y >/dev/null
npm install --no-audit --no-fund playwright-core @ffmpeg-installer/ffmpeg
PLAYWRIGHT_BROWSERS_PATH="$ROOT/tools/browsers" npx playwright-core install chromium-headless-shell
echo "SIAP: alat render terpasang di tools/"
