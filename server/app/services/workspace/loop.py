"""
Putaran kerja role di ruang kerja: model memilih satu tindakan (tulis berkas, jalankan perintah,
baca berkas, selesai), program menjalankannya di dalam pembatas dan menunjukkan hasilnya.
Berkas hasil dikumpulkan dari folder `hasil/`; pemanggil yang menyimpannya ke tugas.
"""

import asyncio
import contextlib
import io
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.services.workspace import facts, folder, sandbox, skills

Ask = Callable[..., Awaitable[dict]]
# Pintu terkontrol ke model gambar: teks perintah -> berkas gambar (PNG atau JPEG)
Draw = Callable[[str], Awaitable[bytes]]

LOOK_SIDE = 1024
MEDIA = {".mp4", ".webm", ".mov", ".gif", ".png", ".jpg", ".jpeg", ".webp", ".mp3", ".wav"}
CHECK_FIRST = (
    "Hasil di hasil/ belum Anda periksa sejak terakhir berubah. Periksa dulu: ambil cuplikan "
    "gambarnya lalu lihat, dan pastikan bagian lain yang diminta (mis. suara, durasi) benar-benar "
    "ada dengan perintah pemeriksa. Baru selesai bila sudah sesuai."
)

MAX_STEPS = 60
MAX_REJECTIONS = 2
MAX_FILE_WRITE = 400_000
READ_LIMIT = 12000
HISTORY_LINES = 14
LINE_LIMIT = 700
MAX_SAME = 3
MAX_BLANK_REJECTIONS = 3

SYSTEM = """Anda adalah role AI yang bekerja di ruang kerja kode milik Anda sendiri, seperti
pengembang yang mengerjakan tugas lewat terminal. Anda menulis kode, memasang paket, menjalankan,
memeriksa hasilnya, dan memperbaiki sampai tugasnya benar-benar jadi.

Keadaan ruang kerja:
- Semua jalur relatif terhadap folder kerja Anda; Anda tidak bisa dan tidak perlu keluar dari situ.
- masukan/ berisi berkas dari pemberi tugas (mis. suara). hasil/ adalah tempat berkas jadi;
  hanya isi hasil/ yang diserahkan.
- Tersedia node, npm, python3, dan git. Paket apa pun boleh dipasang sendiri (npm install,
  pip install --target=. atau venv, mis. paket pembawa ffmpeg seperti ffmpeg-static). Tidak ada
  yang perlu diminta ke pengguna.
- skill/ berisi skill: petunjuk kerja, skrip, dan contoh untuk jenis tugas tertentu (mis. video).
  Bila tugas cocok dengan sebuah skill, BACA SKILL.md-nya dulu lalu ikuti langkahnya.
- Anda tidak bisa melihat konfigurasi server atau rahasia apa pun, dan tidak perlu.
- Tindakan read: path berkas; berkas panjang dibaca bertahap. Bila hasilnya berkata masih ada
  lanjutannya, baca lagi dengan start sesuai petunjuk, jangan mengulang dari awal.
- Tindakan ganti: untuk memperbaiki berkas yang sudah ada TANPA menulis ulang seluruhnya. path =
  berkas, lama = potongan teks persis yang akan diganti (harus muncul tepat satu kali; sertakan
  beberapa baris sekitarnya agar unik), baru = teks penggantinya. Pakai ini untuk perbaikan kecil;
  write hanya untuk berkas baru atau perubahan besar.
- Tindakan lihat: path berkas gambar (png, jpg, webp) di folder kerja; gambarnya ditunjukkan ke
  Anda pada giliran berikutnya. Untuk video, ambil cuplikan gambarnya dulu lalu lihat.
- Tindakan gambar: prompt = gambar yang diinginkan (bahasa Inggris paling baik), path = nama
  berkas tujuan di folder kerja (mis. gambar/robot.png). Dibuat oleh model gambar milik sistem;
  bisa ditolak bila kuotanya habis, maka gambar dengan kode atau pakai berkas dari masukan/.

Cara bekerja:
- Satu tindakan per giliran. Periksa hasil tiap perintah (kode keluar dan teksnya) sebelum maju;
  jangan menganggap sesuatu berhasil tanpa melihat buktinya, mis. cek berkas hasil ada dan
  ukurannya wajar, atau jalankan ffprobe.
- Untuk media berbasis suara, sesuaikan gambar dengan suara yang diunggah: ukur durasi dan jeda
  atau ucapan dari berkas suaranya dengan kode, lalu atur adegan menurut waktu itu.
- Bila perintah gagal, baca galatnya dan perbaiki penyebabnya; jangan mengulang perintah yang
  sama. Bila tidak ada jalan, fail dengan alasan yang jelas.
- Sebelum done, LIHAT hasilnya sendiri (cuplikan gambar) dan periksa tiap permintaan satu per
  satu dengan bukti (suara ada atau tidak, durasi, isi). Hasil yang belum Anda lihat dianggap
  belum diperiksa.
- done hanya bila berkas hasil sudah ada di hasil/. answer = ringkasan singkat bagi pemberi
  tugas: apa yang dibuat, namanya, dan hal yang perlu diketahui. Jangan mengaku sesuatu yang
  tidak Anda periksa."""

VERIFY_SYSTEM = """Anda pemeriksa independen. Anda tidak ikut mengerjakan. Bandingkan PERMINTAAN
dengan FAKTA berkas yang diukur program dan klaim pengerja, lalu nilai apakah hasilnya memenuhi
permintaan. Percayai FAKTA, bukan klaim. Periksa tiap hal yang diminta secara konkret (mis.
durasi, ukuran, jumlah, bahasa, gaya) dan sebut yang tidak terpenuhi atau tidak terbukti.
ok hanya bila semuanya terpenuhi atau terbukti. problems = daftar singkat yang harus diperbaiki.
Bagian "Catatan konsultasi" hanya konteks: jangan menjadikannya syarat dan jangan menolak karena
catatan itu menyebut informasi tidak ditemukan; nilai hanya apa yang diminta pemberi tugas."""

VERIFY_SCHEMA = {
    "type": "OBJECT",
    "properties": {"ok": {"type": "BOOLEAN"}, "problems": {"type": "STRING"}},
    "required": ["ok", "problems"],
}

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "action": {
            "type": "STRING",
            "enum": ["write", "ganti", "run", "read", "lihat", "gambar", "done", "fail"],
        },
        "path": {"type": "STRING"},
        "start": {"type": "INTEGER"},
        "prompt": {"type": "STRING"},
        "content": {"type": "STRING"},
        "lama": {"type": "STRING"},
        "baru": {"type": "STRING"},
        "command": {"type": "STRING"},
        "answer": {"type": "STRING"},
        "reason": {"type": "STRING"},
    },
    "required": ["action"],
}


@dataclass
class _State:
    images: list = field(default_factory=list)
    looked: tuple = ()
    warned: set = field(default_factory=set)


@dataclass
class Result:
    ok: bool
    answer: str
    files: list[Path] = field(default_factory=list)
    steps: int = 0


def _clip(text: str, limit: int = LINE_LIMIT) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _visible(history: list[str], answer: dict) -> bool:
    """Isi berkas yang diminta sudah tampak utuh pada riwayat yang dikirim ke model."""
    try:
        start = max(0, int(answer.get("start") or 0))
    except (TypeError, ValueError):
        start = 0
    mark = f"- isi {answer.get('path')} (huruf {start}-"
    return any(line.startswith(mark) for line in _compact(history[-HISTORY_LINES:]))


def _compact(lines: list[str]) -> list[str]:
    """Pembacaan berkas yang sama diulang: hanya yang terbaru yang utuh, agar prompt tidak
    membengkak tetapi pengetahuan tidak hilang."""
    last = {}
    for i, line in enumerate(lines):
        if line.startswith("- isi "):
            last[line.split(" (huruf ")[0]] = i
    return [
        f"{line.split(': ', 1)[0]}: (isinya ada pada pembacaan yang lebih baru di bawah)"
        if line.startswith("- isi ") and last[line.split(" (huruf ")[0]] != i
        else line
        for i, line in enumerate(lines)
    ]


def _prompt(instruction: str, root: Path, history: list[str], warning: str) -> str:
    files = folder.tree(root)
    lines = [
        f"Tugas:\n{instruction}",
        "",
        "Berkas di folder kerja:",
        *(files or ["(kosong)"]),
        "",
        *(
            ["Skill yang tersedia (baca SKILL.md-nya bila cocok dengan tugas):", *available, ""]
            if (available := skills.listing(root))
            else []
        ),
        "Yang sudah Anda lakukan (lama ke baru):",
        *(_compact(history[-HISTORY_LINES:]) or ["(belum ada)"]),
    ]
    if warning:
        lines += ["", warning]
    return "\n".join(lines)


def _verify_prompt(instruction: str, claim: str, files: list[Path]) -> str:
    measured = [facts.describe(path) for path in files]
    return (
        f"PERMINTAAN:\n{instruction}\n\nKLAIM PENGERJA:\n{claim}\n\n"
        "FAKTA BERKAS HASIL (diukur program):\n" + "\n".join(f"- {line}" for line in measured)
    )


def _signature(root: Path) -> tuple:
    return tuple((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in folder.outputs(root))


def _blank_in(root: Path, files: list[Path]) -> str:
    """Pesan bila ada video yang sebagian layarnya kosong (diukur dari MP4, bukan kata role)."""
    for path in files:
        if path.suffix.lower() != ".mp4":
            continue
        with contextlib.suppress(Exception):
            moments = facts.blank_moments(root, path)
            if moments:
                times = ", ".join(f"{m:g}" for m in moments)
                return (
                    f"{path.name} berisi layar hampir polos satu warna pada detik {times}. "
                    "Biasanya lembar peralihan tidak bergeser keluar atau adegan belum tampil. "
                    "Ambil gambar diam di detik-detik itu, perbaiki, lalu render ulang."
                )
    return ""


def _look(target: Path) -> bytes:
    """Gambar diperkecil agar hemat token, dikirim sebagai WebP."""
    with Image.open(target) as image:
        image = image.convert("RGB")
        image.thumbnail((LOOK_SIDE, LOOK_SIDE))
        buffer = io.BytesIO()
        image.save(buffer, "WEBP", quality=80)
    return buffer.getvalue()


async def _act(root: Path, answer: dict, state: "_State", draw: Draw | None) -> str | None:
    """Jalankan satu tindakan; mengembalikan catatan untuk riwayat, atau None bila tidak sah."""
    action = answer.get("action")
    path = str(answer.get("path") or "").strip()
    if action == "lihat":
        try:
            target = folder.inside(root, path)
            state.images = [(path, _look(target))]
        except folder.OutsideFolder:
            return f"DITOLAK: jalur {path!r} di luar folder kerja."
        except (OSError, UnidentifiedImageError):
            return f"{path}: bukan gambar yang bisa dibuka."
        state.looked = _signature(root)
        return f"melihat {path} (gambarnya terlampir pada giliran ini)"
    if action == "gambar":
        prompt = str(answer.get("prompt") or "").strip()
        if draw is None or not prompt:
            return "DITOLAK: pembuatan gambar tidak tersedia atau perintahnya kosong."
        try:
            target = folder.inside(root, path)
        except folder.OutsideFolder:
            return f"DITOLAK: jalur {path!r} di luar folder kerja."
        try:
            data = await draw(prompt)
        except Exception as exc:  # kuota habis, model tidak tersedia, dan sejenisnya
            return f"GAMBAR GAGAL: {_clip(str(exc), 200)}. Gambar dengan kode atau pakai masukan/."
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return f"membuat gambar {path} ({len(data)} bita)"
    if action == "write":
        content = str(answer.get("content") or "")
        if len(content) > MAX_FILE_WRITE:
            return f"DITOLAK: berkas {path} terlalu besar; pecah menjadi beberapa berkas."
        try:
            target = folder.inside(root, path)
        except folder.OutsideFolder:
            return f"DITOLAK: jalur {path!r} di luar folder kerja."
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"menulis {path} ({len(content)} huruf)"
    if action == "ganti":
        try:
            target = folder.inside(root, path)
        except folder.OutsideFolder:
            return f"DITOLAK: jalur {path!r} di luar folder kerja."
        old, new = str(answer.get("lama") or ""), str(answer.get("baru") or "")
        if not target.is_file():
            return f"DITOLAK: {path} tidak ada; buat dengan write."
        text = target.read_text(encoding="utf-8")
        found = text.count(old) if old else 0
        if found != 1:
            why = "kosong" if not old else f"muncul {found} kali" if found else "tidak ditemukan"
            return f"DITOLAK: potongan lama {why} di {path}; sertakan teks persis dan unik."
        target.write_text(text.replace(old, new, 1), encoding="utf-8")
        return f"mengganti satu bagian di {path} ({len(old)} huruf jadi {len(new)})"
    if action == "run":
        command = str(answer.get("command") or "").strip()
        if not command:
            return "DITOLAK: perintah kosong."
        done = await sandbox.run(root, command)
        status = "WAKTU HABIS" if done.timed_out else f"kode {done.code}"
        return f"$ {_clip(command, 300)} -> {status}: {_clip(done.output, 1400)}"
    if action == "read":
        try:
            target = folder.inside(root, path)
        except folder.OutsideFolder:
            return f"DITOLAK: jalur {path!r} di luar folder kerja."
        if not target.is_file():
            return f"{path}: tidak ada."
        data = target.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return f"{path}: berkas biner, {len(data)} bita."
        try:
            start = max(0, int(answer.get("start") or 0))
        except (TypeError, ValueError):
            start = 0
        end = min(len(text), start + READ_LIMIT)
        more = f" LANJUTAN ADA: baca lagi dengan start={end}." if end < len(text) else " (selesai)"
        return f"isi {path} (huruf {start}-{end} dari {len(text)}){more}: {text[start:end]}"
    return None


def _trace(root: Path, step: int, text: str) -> None:
    """Catatan jalannya kerja untuk dilacak bila gagal; tidak ikut jadi hasil."""
    with contextlib.suppress(OSError):
        log = root / ".tmp" / "riwayat.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as handle:
            handle.write(f"[{step}] {_clip(text, 400)}\n")


def _remember(history: list[str], root: Path, step: int, line: str) -> None:
    history.append(line)
    _trace(root, step, line)


async def work(
    root: Path, instruction: str, ask: Ask, max_steps: int = MAX_STEPS, draw: Draw | None = None
) -> Result:
    history: list[str] = []
    seen: dict[str, int] = {}
    state = _State()
    warning = ""
    rejections = 0
    blanks = 0
    pushed_back = False
    for step in range(1, max_steps + 1):
        images, state.images = state.images, []
        extra = {"images": images} if images else {}
        answer = await ask(SYSTEM, _prompt(instruction, root, history, warning), SCHEMA, **extra)
        action = answer.get("action")
        warning = ""
        _trace(root, step, f"{action} {answer.get('path') or answer.get('command') or ''}")
        if action == "fail" and not pushed_back:
            pushed_back = True
            _remember(
                history,
                root,
                step,
                "- DITOLAK: fail terlalu cepat; baca pesan galatnya dan perbaiki dulu.",
            )
            warning = (
                "Jangan menyerah dulu. Baca pesan galat terakhir, perbaiki perintah atau kodenya, "
                "lalu coba lagi. Nyatakan fail hanya bila benar-benar tidak ada jalan lain."
            )
            continue
        if action == "fail":
            reason = _clip(str(answer.get("reason") or "tanpa penjelasan"), 500)
            return Result(False, reason, steps=step)
        if action == "done":
            files = folder.outputs(root)
            if not files:
                _remember(
                    history, root, step, "- DITOLAK: done, tetapi folder hasil/ masih kosong."
                )
                warning = "Folder hasil/ masih kosong. Buat berkas hasilnya dulu."
                continue
            signature = _signature(root)
            visual = any(p.suffix.lower() in MEDIA for p in files)
            if visual and signature != state.looked and signature not in state.warned:
                state.warned.add(signature)
                _remember(
                    history,
                    root,
                    step,
                    "- DITOLAK: done, tetapi hasil belum diperiksa dengan dilihat.",
                )
                warning = CHECK_FIRST
                continue
            if blanks < MAX_BLANK_REJECTIONS:
                empty = await asyncio.to_thread(_blank_in, root, files)
                if empty:
                    blanks += 1
                    _remember(history, root, step, f"- DITOLAK program: {empty}")
                    warning = f"Pemeriksaan otomatis menolak video: {empty}"
                    continue
            claim = str(answer.get("answer") or "").strip()
            if rejections < MAX_REJECTIONS:
                verdict = await ask(
                    VERIFY_SYSTEM, _verify_prompt(instruction, claim, files), VERIFY_SCHEMA
                )
                if verdict.get("ok") is False:
                    rejections += 1
                    problems = _clip(str(verdict.get("problems") or "belum sesuai"), 600)
                    _remember(history, root, step, f"- DITOLAK pemeriksa independen: {problems}")
                    warning = f"Pemeriksa independen menolak hasil ini. Perbaiki: {problems}"
                    continue
            return Result(True, claim, files, step)
        mark = (
            f"{action}|{answer.get('path')}|{answer.get('command')}|{hash(answer.get('content'))}"
        )
        seen[mark] = seen.get(mark, 0) + 1
        if seen[mark] >= MAX_SAME:
            warning = "PERINGATAN: tindakan yang sama sudah diulang tanpa hasil baru. Ganti cara."
        if action == "read" and _visible(history, answer):
            note = (
                f"DITOLAK: isi {answer.get('path')} sudah ada di riwayat di atas; pakai itu, "
                "jangan membaca lagi."
            )
            _remember(history, root, step, f"- {note}")
            warning = (
                f"Isi {answer.get('path')} SUDAH tertera pada riwayat di atas. Tindakan berikutnya "
                "harus ganti, write, atau run, bukan read."
            )
            continue
        try:
            note = await _act(root, answer, state, draw)
        except sandbox.SandboxUnavailable as exc:
            return Result(False, str(exc), steps=step)
        _remember(history, root, step, f"- {note or 'DITOLAK: tindakan tidak dikenal.'}")
    return Result(False, "Langkah habis sebelum hasilnya jadi.", folder.outputs(root), max_steps)
