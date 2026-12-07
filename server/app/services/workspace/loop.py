"""
Putaran kerja role di ruang kerja: model memilih satu tindakan (tulis berkas, jalankan perintah,
baca berkas, selesai), program menjalankannya di dalam pembatas dan menunjukkan hasilnya.
Berkas hasil dikumpulkan dari folder `hasil/`; pemanggil yang menyimpannya ke tugas.
"""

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

MAX_STEPS = 40
MAX_REJECTIONS = 2
MAX_FILE_WRITE = 400_000
READ_LIMIT = 4000
HISTORY_LINES = 14
LINE_LIMIT = 700
MAX_SAME = 3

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
ok hanya bila semuanya terpenuhi atau terbukti. problems = daftar singkat yang harus diperbaiki."""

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
            "enum": ["write", "run", "read", "lihat", "gambar", "done", "fail"],
        },
        "path": {"type": "STRING"},
        "prompt": {"type": "STRING"},
        "content": {"type": "STRING"},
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
        *(history[-HISTORY_LINES:] or ["(belum ada)"]),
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
            text = data[:READ_LIMIT].decode("utf-8")
        except UnicodeDecodeError:
            return f"{path}: berkas biner, {len(data)} bita."
        return f"isi {path}: {_clip(text, READ_LIMIT)}"
    return None


async def work(
    root: Path, instruction: str, ask: Ask, max_steps: int = MAX_STEPS, draw: Draw | None = None
) -> Result:
    history: list[str] = []
    seen: dict[str, int] = {}
    state = _State()
    warning = ""
    rejections = 0
    for step in range(1, max_steps + 1):
        images, state.images = state.images, []
        extra = {"images": images} if images else {}
        answer = await ask(SYSTEM, _prompt(instruction, root, history, warning), SCHEMA, **extra)
        action = answer.get("action")
        warning = ""
        if action == "fail":
            reason = _clip(str(answer.get("reason") or "tanpa penjelasan"), 500)
            return Result(False, reason, steps=step)
        if action == "done":
            files = folder.outputs(root)
            if not files:
                history.append("- DITOLAK: done, tetapi folder hasil/ masih kosong.")
                warning = "Folder hasil/ masih kosong. Buat berkas hasilnya dulu."
                continue
            signature = _signature(root)
            visual = any(p.suffix.lower() in MEDIA for p in files)
            if visual and signature != state.looked and signature not in state.warned:
                state.warned.add(signature)
                history.append("- DITOLAK: done, tetapi hasil belum diperiksa dengan dilihat.")
                warning = CHECK_FIRST
                continue
            claim = str(answer.get("answer") or "").strip()
            if rejections < MAX_REJECTIONS:
                verdict = await ask(
                    VERIFY_SYSTEM, _verify_prompt(instruction, claim, files), VERIFY_SCHEMA
                )
                if verdict.get("ok") is False:
                    rejections += 1
                    problems = _clip(str(verdict.get("problems") or "belum sesuai"), 600)
                    history.append(f"- DITOLAK pemeriksa independen: {problems}")
                    warning = f"Pemeriksa independen menolak hasil ini. Perbaiki: {problems}"
                    continue
            return Result(True, claim, files, step)
        mark = (
            f"{action}|{answer.get('path')}|{answer.get('command')}|{hash(answer.get('content'))}"
        )
        seen[mark] = seen.get(mark, 0) + 1
        if seen[mark] >= MAX_SAME:
            warning = "PERINGATAN: tindakan yang sama sudah diulang tanpa hasil baru. Ganti cara."
        try:
            note = await _act(root, answer, state, draw)
        except sandbox.SandboxUnavailable as exc:
            return Result(False, str(exc), steps=step)
        history.append(f"- {note or 'DITOLAK: tindakan tidak dikenal.'}")
    return Result(False, "Langkah habis sebelum hasilnya jadi.", folder.outputs(root), max_steps)
