#!/usr/bin/env bash
# Menyalakan MBUTI untuk pengembangan dalam satu perintah: Redis (bila belum), API, tiga worker Celery,
# penjadwal, dan frontend; gateway WhatsApp tidak resmi bila diminta. Ctrl+C mematikan semuanya.
#
#   ./jalankan.sh             menyalakan semuanya
#   ./jalankan.sh --migrasi   menjalankan  alembic upgrade head  dulu
#   ./jalankan.sh --wa        ikut menyalakan whatsapp-gateway (QR dipindai di log/wa.log)
#
# Keluaran tiap layanan ditulis ke log/<nama>.log dan ditampilkan bersama di terminal ini.
# Persiapan sekali (venv, npm install, .env, database, akun) tetap mengikuti README.

set -uo pipefail
set -m   # tiap layanan dalam grup prosesnya sendiri, agar anak prosesnya ikut dimatikan

ROOT="$(cd "$(dirname "$0")" && pwd)"
SERVER="$ROOT/server"
ADMIN="$ROOT/admin"
LOG="$ROOT/log"

MIGRASI=0
WA=0
for arg in "$@"; do
  case "$arg" in
    --migrasi) MIGRASI=1 ;;
    --wa) WA=1 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Pilihan tidak dikenal: $arg (lihat --help)"; exit 2 ;;
  esac
done

gagal() { echo "GAGAL: $*" >&2; exit 1; }

# ---------- Pemeriksaan awal ----------
[ -x "$SERVER/.venv/bin/python" ] || gagal "venv backend belum ada. Ikuti 'Persiapan (sekali)' di README."
[ -f "$SERVER/.env" ] || gagal "server/.env belum ada (cp server/.env.example server/.env)."
[ -d "$ADMIN/node_modules" ] || gagal "admin/node_modules belum ada (cd admin && npm install)."
[ -f "$ADMIN/.env.local" ] || gagal "admin/.env.local belum ada (cp admin/.env.example admin/.env.local)."

for port in 8000 3000; do
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    gagal "port $port sudah dipakai. Matikan dulu proses lama (lsof -nP -iTCP:$port -sTCP:LISTEN)."
  fi
done

# Node sesuai .nvmrc bila nvm terpasang
if [ -s "${NVM_DIR:-$HOME/.nvm}/nvm.sh" ]; then
  # shellcheck disable=SC1091
  . "${NVM_DIR:-$HOME/.nvm}/nvm.sh"
  cd "$ROOT" && { nvm use >/dev/null 2>&1 || echo "Peringatan: versi Node di .nvmrc belum terpasang (nvm install)."; }
fi

# Redis
if ! redis-cli ping >/dev/null 2>&1; then
  echo "Redis belum menyala, menyalakan lewat Homebrew..."
  brew services start redis >/dev/null || gagal "Redis tidak bisa dinyalakan (brew install redis)."
  for _ in $(seq 1 20); do redis-cli ping >/dev/null 2>&1 && break; sleep 0.5; done
  redis-cli ping >/dev/null 2>&1 || gagal "Redis tidak menjawab."
fi
echo "Redis: siap"

mkdir -p "$LOG"
# tail penampil log dari jalankan sebelumnya yang tidak ikut mati akan menggandakan tiap baris
if [ -f "$LOG/.tail.pid" ]; then
  lama="$(cat "$LOG/.tail.pid")"
  ps -p "$lama" -o command= 2>/dev/null | grep -q '^tail ' && kill "$lama" 2>/dev/null
  rm -f "$LOG/.tail.pid"
fi
cd "$SERVER" || exit 1
# shellcheck disable=SC1091
source .venv/bin/activate

if [ "$MIGRASI" = 1 ]; then
  echo "Menjalankan migrasi database..."
  alembic upgrade head || gagal "migrasi gagal."
fi

# ---------- Menyalakan layanan ----------
PIDS=()
NAMES=()

mulai() {  # mulai <nama> <folder> <perintah...>
  local nama="$1" dir="$2"; shift 2
  : > "$LOG/$nama.log"
  (cd "$dir" && exec "$@") >>"$LOG/$nama.log" 2>&1 &
  PIDS+=("$!")
  NAMES+=("$nama")
  echo "  $nama (pid $!) -> log/$nama.log"
}

berhenti() {
  trap - INT TERM HUP EXIT
  [ "${#PIDS[@]}" -eq 0 ] && exit 0
  echo
  echo "Mematikan semua layanan..."
  for pid in "${PIDS[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null; done
  for _ in $(seq 1 20); do
    local hidup=0
    for pid in "${PIDS[@]}"; do kill -0 "$pid" 2>/dev/null && hidup=1; done
    [ "$hidup" = 0 ] && break
    sleep 0.5
  done
  for pid in "${PIDS[@]}"; do kill -KILL -- "-$pid" 2>/dev/null; done
  [ -n "${TAIL_PID:-}" ] && kill "$TAIL_PID" 2>/dev/null
  rm -f "$LOG/.tail.pid"
  echo "Selesai. Redis dibiarkan menyala (brew services stop redis untuk mematikannya)."
  exit 0
}
trap berhenti INT TERM HUP EXIT

CELERY=(celery -A app.workers.celery_app)
echo "Menyalakan layanan:"
# --reload-dir app: ubah tes tidak menyalakan ulang API; --timeout-graceful-shutdown: koneksi yang
# menggantung (mis. SSE) tidak boleh menahan penyalaan ulang
mulai api "$SERVER" uvicorn main:app --reload --reload-dir app --timeout-graceful-shutdown 3 \
  --host 127.0.0.1 --port 8000
# Worker menyala ulang sendiri bila ada file Python di server/app yang berubah (tugas yang
# sedang berjalan ikut terhenti, seperti dinyalakan ulang manual)
muat_ulang() {  # muat_ulang <nama> <argumen worker...>
  local nama="$1"; shift
  mulai "$nama" "$SERVER" watchfiles --filter python "${CELERY[*]} worker $*" app
}
muat_ulang worker-umum -Q default,ingestion --concurrency=2 -n umum@%h --loglevel=info
muat_ulang worker-eksekusi -Q execution --concurrency=1 -n eksekusi@%h --loglevel=info
muat_ulang worker-browser -Q browser --concurrency=1 -n browser@%h --loglevel=info
mulai penjadwal "$SERVER" "${CELERY[@]}" beat --loglevel=info
mulai frontend "$ADMIN" npm run dev

if [ "$WA" = 1 ]; then
  [ -d "$ROOT/whatsapp-gateway/node_modules" ] || gagal "whatsapp-gateway/node_modules belum ada (npm install)."
  WA_SECRET="$(grep -E '^WA_GATEWAY_SECRET=' "$SERVER/.env" | tail -1 | cut -d= -f2-)"
  [ -n "$WA_SECRET" ] || gagal "WA_GATEWAY_SECRET di server/.env kosong."
  mulai wa "$ROOT/whatsapp-gateway" env WA_GATEWAY_SECRET="$WA_SECRET" BACKEND_URL=http://127.0.0.1:8000 \
    LOG_LEVEL=info npm start
fi

# ---------- Menunggu API ----------
echo "Menunggu API siap (database jarak jauh bisa lambat)..."
SIAP=0
for _ in $(seq 1 90); do
  kode="$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/v1/health || true)"
  if [ "$kode" = 200 ]; then SIAP=1; break; fi
  kill -0 "${PIDS[0]}" 2>/dev/null || { echo "API berhenti; lihat log/api.log:"; tail -20 "$LOG/api.log"; break; }
  sleep 1
done
if [ "$SIAP" = 1 ]; then
  echo "API: siap  http://localhost:8000/api/v1/health"
else
  echo "Peringatan: API belum sehat (kode ${kode:-?}). Periksa log/api.log."
fi
echo "Frontend: http://localhost:3000"
echo "Tekan Ctrl+C untuk mematikan semuanya."
echo

# ---------- Menampilkan log ----------
cd "$LOG" || exit 1
tail -n 0 -F "${NAMES[@]/%/.log}" &
TAIL_PID=$!
echo "$TAIL_PID" > "$LOG/.tail.pid"
wait "$TAIL_PID"
