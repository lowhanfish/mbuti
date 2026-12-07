"""
Fakta berkas hasil yang diukur program, bukan dikatakan role: ukuran, serta durasi dan resolusi
untuk MP4, ukuran piksel untuk gambar. Pemeriksa independen membandingkannya dengan permintaan.
"""

import struct
import subprocess
from pathlib import Path

from PIL import Image, UnidentifiedImageError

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
    return found[0] if found else None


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
        done = subprocess.run(
            [str(ffmpeg), "-v", "error", "-ss", str(moment), "-i", str(video), "-frames:v", "1",
             "-vf", "scale=96:-1,format=gray", "-f", "rawvideo", "-"],
            capture_output=True, timeout=60, check=False,
        )  # fmt: skip
        if not done.stdout:
            continue
        pixels = list(done.stdout)
        mean = sum(pixels) / len(pixels)
        deviation = (sum((p - mean) ** 2 for p in pixels) / len(pixels)) ** 0.5
        if deviation < flat:
            blank.append(moment)
    return blank
