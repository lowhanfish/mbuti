"""Transkrip lampiran audio untuk role perencana dan pemeriksa (menggunakan Whisper lokal)."""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import TaskAttachment
from app.services.knowledge import storage
from app.services.workspace import folder, sandbox

logger = logging.getLogger("mbuti.audio")
MAX_TRANSCRIPT_CHARS = 12000
TRANSCRIBE_TIMEOUT = 180


def format_transcript(file_name: str, data: dict) -> str:
    """Format JSON transkrip Whisper menjadi ringkasan ber-cap waktu yang mudah dibaca model."""
    durasi = data.get("durasi")
    header = f"Berkas audio: {file_name}"
    if isinstance(durasi, int | float):
        header += f" (durasi total {float(durasi):.2f} detik)"

    segments = data.get("kalimat") or data.get("segmen") or []
    lines = [header]
    if segments:
        lines.append("Segmen narasi per cap waktu:")
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            mulai = seg.get("mulai")
            selesai = seg.get("selesai")
            teks = str(seg.get("teks") or "").strip()
            if not teks:
                continue
            if isinstance(mulai, int | float) and isinstance(selesai, int | float):
                lines.append(f"[{float(mulai):.2f}s - {float(selesai):.2f}s] {teks}")
            else:
                lines.append(teks)
    else:
        teks_penuh = str(data.get("teks") or "").strip()
        if not teks_penuh and isinstance(data.get("kata"), list):
            teks_penuh = " ".join(
                str(w.get("kata") or "").strip()
                for w in data["kata"]
                if isinstance(w, dict) and w.get("kata")
            )
        if teks_penuh:
            lines.append(teks_penuh)

    text = "\n".join(lines)
    if len(text) > MAX_TRANSCRIPT_CHARS:
        text = text[: MAX_TRANSCRIPT_CHARS - 24].rstrip() + "\n...(transkrip dipotong)"
    return text


def _find_transcriber(organization_id: uuid.UUID) -> tuple[Path, Path, Path] | None:
    """
    Cari `(folder_kerja, python_whisper, script_transkrip)` yang siap pakai, hanya di ruang kerja
    organisasi yang sama.
    """
    base = settings.WORKSPACE_DIR.resolve() / str(organization_id)
    if not base.is_dir():
        return None
    for py in sorted(base.glob("*/tools/whisper-venv/bin/python")):
        root = py.parents[3]
        script = root / "skill" / "suara-subtitle" / "transkrip.py"
        if py.is_file() and script.is_file():
            return root, py, script
    return None


def _transcribe_file(organization_id: uuid.UUID, audio_path: Path) -> dict | None:
    """
    Jalankan transkrip lokal lalu kembalikan payload JSON. Python dan skripnya berada di folder
    yang bisa ditulis role, jadi dijalankan di dalam pembatas, pada salinan berkas audionya.
    """
    if not audio_path.is_file():
        return None
    found = _find_transcriber(organization_id)
    if found is None:
        logger.warning("Whisper lokal belum tersedia di ruang kerja; melewati transkrip audio.")
        return None
    root, py, script = found
    (root / folder.TEMP_DIR).mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mbuti-asr-", dir=root / folder.TEMP_DIR) as tmp:
        source = Path(tmp) / f"audio{audio_path.suffix}"
        out_json = Path(tmp) / "transkrip.json"
        try:
            shutil.copyfile(audio_path, source)
            proc = sandbox.run_program(
                root,
                [str(py), str(script), str(source), str(out_json), "--bahasa", "id",
                 "--model", "small"],
                TRANSCRIBE_TIMEOUT,
            )  # fmt: skip
        except (OSError, subprocess.SubprocessError, sandbox.SandboxUnavailable) as exc:
            logger.warning("Transkrip audio gagal dijalankan (%s): %s", audio_path.name, exc)
            return None
        # Tautan simbolik buatan role tidak diikuti keluar folder kerja
        if proc.returncode != 0 or out_json.is_symlink() or not out_json.is_file():
            logger.warning(
                "Transkrip audio keluar kode %s (%s): %s",
                proc.returncode,
                audio_path.name,
                (proc.stderr or proc.stdout).decode("utf-8", "replace")[-300:],
            )
            return None
        try:
            data = json.loads(out_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Gagal membaca JSON transkrip (%s): %s", audio_path.name, exc)
            return None
        return data if isinstance(data, dict) else None


async def transcript_materials(
    session: AsyncSession, organization_id: uuid.UUID, attachment_ids: list[uuid.UUID]
) -> list[tuple[str, str]]:
    """
    Siapkan materi transkrip audio (dengan cap waktu) dari lampiran audio pada tugas.
    Hasil disimpan di `attachment.exif["transcript"]` agar tidak ditranskrip ulang.
    """
    if not attachment_ids:
        return []
    rows = {
        row.id: row
        for row in await session.scalars(
            select(TaskAttachment).where(
                TaskAttachment.id.in_(attachment_ids),
                TaskAttachment.organization_id == organization_id,
                TaskAttachment.mime_type.startswith("audio/"),
            )
        )
    }
    if not rows:
        return []

    formatted: list[str] = []
    for attachment_id in attachment_ids:
        attachment = rows.get(attachment_id)
        if attachment is None:
            continue
        exif = attachment.exif if isinstance(attachment.exif, dict) else {}
        cached = exif.get("transcript")
        data = cached if isinstance(cached, dict) and cached.get("durasi") is not None else None
        if data is None:
            audio_path = storage.path_of(attachment.storage_path)
            data = await asyncio.to_thread(_transcribe_file, organization_id, audio_path)
            if data is None:
                continue
            attachment.exif = {**exif, "transcript": data}
            await session.flush()
        formatted.append(format_transcript(attachment.file_name, data))

    if not formatted:
        return []
    return [("Transkrip audio lampiran (dengan cap waktu)", "\n\n".join(formatted))]
