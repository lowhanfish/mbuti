"""
Fakta berkas hasil yang diukur program, bukan dikatakan role: ukuran, serta durasi dan resolusi
untuk MP4, ukuran piksel untuk gambar. Pemeriksa independen membandingkannya dengan permintaan.
"""

import io
import shutil
import struct
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, UnidentifiedImageError

from app.services.workspace import sandbox

CONTAINERS = {b"moov", b"trak", b"mdia"}


def _boxes(data: bytes, start: int, end: int):
    position = start
    while position + 8 <= end:
        size, kind = struct.unpack(">I4s", data[position : position + 8])
        header = 8
        if size == 1 and position + 16 <= end:
            size = struct.unpack(">Q", data[position + 8 : position + 16])[0]
            header = 16
        if size == 0:
            size = end - position
        if size < header:
            return
        yield kind, position + header, min(position + size, end)
        position += size


def _mp4(data: bytes) -> dict:
    found: dict = {}

    def walk(start: int, end: int) -> None:
        for kind, body, stop in _boxes(data, start, end):
            if kind in CONTAINERS:
                walk(body, stop)
            elif kind == b"mvhd" and "detik" not in found:
                version = data[body]
                if version == 1:
                    scale, length = struct.unpack(">IQ", data[body + 20 : body + 32])
                else:
                    scale, length = struct.unpack(">II", data[body + 12 : body + 20])
                if scale:
                    found["detik"] = round(length / scale, 1)
            elif kind == b"tkhd" and "lebar" not in found:
                width, height = struct.unpack(">II", data[stop - 8 : stop])
                if width >> 16 and height >> 16:
                    found["lebar"], found["tinggi"] = width >> 16, height >> 16
            elif kind == b"hdlr" and b"soun" in data[body:stop]:
                found["audio"] = True

    walk(0, len(data))
    return found


def describe(path: Path) -> str:
    """Satu baris fakta untuk satu berkas hasil."""
    size = path.stat().st_size
    parts = [f"{path.name}: {size} bita"]
    suffix = path.suffix.lower()
    try:
        if suffix in {".mp4", ".mov", ".m4a"}:
            facts = _mp4(path.read_bytes())
            if facts.get("detik") is not None:
                parts.append(f"durasi {facts['detik']} detik")
                parts.append("dengan audio" if facts.get("audio") else "tanpa audio")
            if "lebar" in facts:
                parts.append(f"ukuran {facts['lebar']}x{facts['tinggi']} piksel")
        elif suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
            with Image.open(path) as image:
                parts.append(f"ukuran {image.width}x{image.height} piksel")
    except (OSError, struct.error, UnidentifiedImageError, IndexError):
        parts.append("(isinya tidak terbaca)")
    return ", ".join(parts)


def _ffmpeg(root: Path) -> Path | None:
    found = sorted((root / "tools").glob("node_modules/@ffmpeg-installer/*/ffmpeg"))
    if found:
        return found[0]
    which = shutil.which("ffmpeg")
    return Path(which) if which else None


def image_webp(path: Path, max_side: int = 1280) -> bytes | None:
    """Konversi gambar hasil menjadi WebP berukuran terukur untuk ditampilkan & diperiksa role."""
    try:
        with Image.open(path) as img:
            rgb = img.convert("RGB")
            rgb.thumbnail((max_side, max_side))
            buf = io.BytesIO()
            rgb.save(buf, format="WEBP", quality=82)
            return buf.getvalue()
    except (OSError, UnidentifiedImageError):
        return None


def contact_sheets(
    root: Path, video: Path, cols: int = 3, rows: int = 3, max_sheets: int = 2
) -> list[bytes]:
    """
    Buat 1-2 lembar contact sheet WebP berisi cuplikan berlabel detik dari MP4/MOV
    agar pemeriksa visual bisa mengaudit tiap adegan tanpa memutar berkas video.
    """
    ffmpeg = _ffmpeg(root)
    if ffmpeg is None or not video.is_file():
        return []
    try:
        info = _mp4(video.read_bytes())
    except OSError:
        return []
    seconds = info.get("detik")
    if not seconds or seconds <= 0:
        return []

    sheets_count = 1 if seconds <= 25 else max(1, max_sheets)
    per_sheet = cols * rows
    total = sheets_count * per_sheet
    span = max(0.2, seconds - 0.3)

    frames: list[tuple[float, Image.Image]] = []
    for idx in range(total):
        moment = round(0.15 + span * (idx + 0.5) / total, 1)
        try:
            done = sandbox.run_program(
                root,
                [str(ffmpeg), "-nostdin", "-v", "error", "-ss", str(moment), "-i", str(video),
                 "-frames:v", "1", "-vf", "scale=360:-1", "-f",
                 "image2pipe", "-vcodec", "png", "-"],
                30,
            )  # fmt: skip
        except (OSError, subprocess.SubprocessError, sandbox.SandboxUnavailable):
            continue
        if not done.stdout:
            continue
        try:
            with Image.open(io.BytesIO(done.stdout)) as frame:
                frames.append((moment, frame.convert("RGB")))
        except (OSError, UnidentifiedImageError):
            continue

    if not frames:
        return []

    cell_w = max(img.width for _, img in frames)
    cell_h = max(img.height for _, img in frames)
    pad = 8
    sheets: list[bytes] = []
    for s in range(0, len(frames), per_sheet):
        batch = frames[s : s + per_sheet]
        sheet_w = cols * cell_w + (cols + 1) * pad
        sheet_h = rows * cell_h + (rows + 1) * pad
        canvas = Image.new("RGB", (sheet_w, sheet_h), (24, 24, 32))
        draw = ImageDraw.Draw(canvas)
        for i, (moment, img) in enumerate(batch):
            r, c = divmod(i, cols)
            x = pad + c * (cell_w + pad)
            y = pad + r * (cell_h + pad)
            canvas.paste(img, (x, y))
            label = f"t={moment:.1f}s"
            draw.rectangle([x + 6, y + 6, x + 92, y + 26], fill=(15, 23, 42))
            draw.text((x + 11, y + 9), label, fill=(255, 255, 255))
        buf = io.BytesIO()
        canvas.save(buf, format="WEBP", quality=82)
        sheets.append(buf.getvalue())
    return sheets


def blank_moments(
    root: Path, video: Path, count: int = 10, flat: float = 8.0
) -> list[float] | None:
    """Detik pada video yang gambarnya hampir satu warna (layar kosong); None bila tak terukur.

    Diukur program dari MP4 akhir, bukan dari kata role: cuplikan tersebar merata, lalu
    simpangan baku kecerahan tiap cuplikan. Adegan nyata punya simpangan puluhan; bidang polos
    hampir nol.
    """
    ffmpeg = _ffmpeg(root)
    info = _mp4(video.read_bytes()) if video.suffix.lower() == ".mp4" else {}
    seconds = info.get("detik")
    if ffmpeg is None or not seconds:
        return None
    blank = []
    for i in range(count):
        moment = round(seconds * (i + 0.5) / count, 2)
        done = sandbox.run_program(
            root,
            [str(ffmpeg), "-nostdin", "-v", "error", "-ss", str(moment), "-i", str(video),
             "-frames:v", "1", "-vf", "scale=96:-1,format=gray", "-f", "rawvideo", "-"],
            60,
        )  # fmt: skip
        if not done.stdout:
            continue
        pixels = list(done.stdout)
        mean = sum(pixels) / len(pixels)
        deviation = (sum((p - mean) ** 2 for p in pixels) / len(pixels)) ** 0.5
        if deviation < flat:
            blank.append(moment)
    return blank
