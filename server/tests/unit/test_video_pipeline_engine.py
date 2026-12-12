"""Uji unit untuk perbaikan alur studio multi-role dan media video."""

from __future__ import annotations

import datetime
import io
import json
import shutil
import subprocess
import uuid
from types import SimpleNamespace

from PIL import Image

from app.core.config import settings
from app.services.engine import audio, execution
from app.services.workspace import facts, step


def test_workspace_instruction_separates_required_and_consult():
    task = SimpleNamespace(title="Buat Video Papercut", brief="Ikuti shotlist.")
    materials = [
        ("Hasil dari Faisal", "Shotlist adegan 1-10."),
        ("Catatan pemeriksaan", "Perbaiki watermark."),
        ("Masukan konsultasi dari Sekre", "Dokumen tidak ditemukan."),
    ]
    text = step._instruction(task, materials, ["narasi.mp3", "logo.jpg"])
    assert "ACUAN WAJIB DARI TIM & PEMERIKSA" in text
    assert text.index("Hasil dari Faisal") < text.index("Catatan konsultasi")
    assert "Catatan pemeriksaan:\nPerbaiki watermark." in text
    assert "Masukan konsultasi dari Sekre:\nDokumen tidak ditemukan." in text
    assert "Berkas masukan dari pemberi tugas: masukan/narasi.mp3, masukan/logo.jpg" in text


def test_format_transcript_with_timestamps():
    payload = {
        "durasi": 14.5,
        "kalimat": [
            {"mulai": 0.0, "selesai": 5.2, "teks": "Fenomena lucu di Facebook."},
            {"mulai": 5.2, "selesai": 14.5, "teks": "Karyawan virtual gaya Nintendo."},
        ],
    }
    formatted = audio.format_transcript("narasi.mp3", payload)
    assert "narasi.mp3 (durasi total 14.50 detik)" in formatted
    assert "[0.00s - 5.20s] Fenomena lucu di Facebook." in formatted
    assert "[5.20s - 14.50s] Karyawan virtual gaya Nintendo." in formatted


def test_image_webp_and_contact_sheets(tmp_path, monkeypatch):
    png = tmp_path / "contoh.png"
    Image.new("RGB", (1600, 900), (20, 120, 200)).save(png)
    webp_bytes = facts.image_webp(png, max_side=640)
    assert webp_bytes is not None and len(webp_bytes) > 50

    root = tmp_path / "ws"
    (root / "tools").mkdir(parents=True)

    # 1) Uji contact_sheets dengan ffmpeg tiruan yang deterministik
    fake_png_buf = io.BytesIO()
    Image.new("RGB", (360, 640), (230, 110, 80)).save(fake_png_buf, format="PNG")
    fake_png = fake_png_buf.getvalue()

    dummy_mp4 = tmp_path / "dummy.mp4"
    dummy_mp4.write_bytes(b"dummy")
    monkeypatch.setattr(facts, "_ffmpeg", lambda _root: tmp_path / "ffmpeg-fake")
    monkeypatch.setattr(facts, "_mp4", lambda _data: {"detik": 30.0})
    monkeypatch.setattr(
        facts.sandbox,
        "run_program",
        lambda *_args: SimpleNamespace(returncode=0, stdout=fake_png),
    )
    sheets = facts.contact_sheets(root, dummy_mp4, cols=3, rows=3, max_sheets=2)
    assert len(sheets) == 2 and all(s[:4] == b"RIFF" for s in sheets)

    # 2) Uji integrasi nyata bila ffmpeg terpasang di mesin/workspace
    monkeypatch.undo()
    candidates = sorted(
        settings.WORKSPACE_DIR.glob("*/*/tools/node_modules/@ffmpeg-installer/*/ffmpeg")
    )
    real_ffmpeg = str(candidates[0]) if candidates else shutil.which("ffmpeg")
    if not real_ffmpeg:
        return

    # Di dalam pembatas hanya folder kerja yang terbaca: program dan videonya disalin ke sana
    real_ffmpeg = shutil.copy(real_ffmpeg, root / "tools" / "ffmpeg")
    mp4 = root / "klip.mp4"
    proc = subprocess.run(
        [
            real_ffmpeg,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=orange:s=360x640:d=3",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(mp4),
        ],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0 or not mp4.is_file():
        return
    monkeypatch.setattr(facts, "_ffmpeg", lambda _root: real_ffmpeg)
    real_sheets = facts.contact_sheets(root, mp4, cols=2, rows=2, max_sheets=1)
    assert len(real_sheets) == 1 and real_sheets[0][:4] == b"RIFF"


def test_properti_watermark_dispatch_present():
    properti_js = (
        step.Path(__file__).resolve().parents[2] / "skills" / "video-kartun" / "properti.js"
    )
    source = properti_js.read_text(encoding="utf-8")
    assert "if (jenis === 'watermark')" in source
    assert "return { el: img, gerak() {} };" in source
    assert isinstance(uuid.uuid4(), uuid.UUID)


def test_rakit_js_builds_html_and_audio_cfg(tmp_path):
    node = shutil.which("node")
    assert node is not None
    rakit_js = step.Path(__file__).resolve().parents[2] / "skills" / "video-kartun" / "rakit.js"
    masukan = tmp_path / "masukan"
    masukan.mkdir()
    Image.new("RGB", (64, 64), (10, 40, 90)).save(masukan / "logo-beevoralabs.jpg")
    skrip = tmp_path / "skrip.json"
    skrip.write_text(
        json.dumps(
            {
                "judul": "Uji Rakit",
                "durasi": 36.0,
                "watermark": "masukan/logo-beevoralabs.jpg",
                "adegan": [
                    {"mulai": 0, "sampai": 6, "judul": "Satu", "logo": ["facebook"]},
                    {"mulai": 6, "sampai": 12, "judul": "Dua", "logo": ["nintendo"]},
                    {"mulai": 12, "sampai": 18, "judul": "Tiga", "logo": ["anthropic", "opus"]},
                    {"mulai": 18, "sampai": 24, "judul": "Empat", "logo": ["codex", "antigravity"]},
                    {"mulai": 24, "sampai": 30, "judul": "Lima", "logo": ["whatsapp", "hermes"]},
                ],
                "penutup": {"mulai": 30, "judul": "Selesai", "domain": "beevoralabs.com"},
            }
        ),
        encoding="utf-8",
    )
    out_html = tmp_path / "video" / "index.html"
    out_cfg = tmp_path / "video" / "audio-cfg.json"
    proc = subprocess.run(
        [node, str(rakit_js), str(skrip), str(out_html), str(out_cfg)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    html = out_html.read_text(encoding="utf-8")
    assert "Properti.watermark" in html
    assert "Peralihan.rangkai" in html
    assert "Rig.buat" in html
    assert "Properti.logo" in html
    assert "beevoralabs.com" in html
    cfg = json.loads(out_cfg.read_text(encoding="utf-8"))
    assert len(cfg["sfx"]) > 8


async def test_review_attachment_ids_keeps_only_latest_per_hasil_filename():
    t0 = datetime.datetime(2026, 12, 8, 1, 0, tzinfo=datetime.UTC)
    id_old, id_new, id_logo = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    rows = [
        SimpleNamespace(id=id_logo, source="unggah", file_name="logo.jpg", created_at=t0),
        SimpleNamespace(
            id=id_old,
            source="hasil",
            file_name="final.mp4",
            created_at=t0 + datetime.timedelta(minutes=1),
        ),
        SimpleNamespace(
            id=id_new,
            source="hasil",
            file_name="final.mp4",
            created_at=t0 + datetime.timedelta(minutes=5),
        ),
    ]

    class FakeSession:
        async def scalars(self, _query):
            return rows

    task = SimpleNamespace(id=uuid.uuid4())
    review_step = SimpleNamespace(via_relation_id=None, kind="review")
    got = await execution._attachment_ids(FakeSession(), task, review_step)
    assert got == [id_new, id_logo]


def test_transcriber_only_from_same_organization(tmp_path, monkeypatch):
    """Ruang kerja organisasi lain tidak dipakai untuk mentranskrip."""
    org, other = uuid.uuid4(), uuid.uuid4()
    root = tmp_path / str(other) / str(uuid.uuid4())
    for path in ("tools/whisper-venv/bin/python", "skill/suara-subtitle/transkrip.py"):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text("")
    monkeypatch.setattr(settings, "WORKSPACE_DIR", tmp_path)
    assert audio._find_transcriber(org) is None
    assert audio._find_transcriber(other)[0] == root.resolve()
