"""Putaran kerja role di ruang kerja, dengan model naskah."""

import shutil
import sys
import uuid

import pytest
from PIL import Image

from app.services.workspace import folder, loop

pytestmark = pytest.mark.skipif(
    not (shutil.which("sandbox-exec") if sys.platform == "darwin" else shutil.which("bwrap")),
    reason="pembatas ruang kerja tidak ada di mesin ini",
)


@pytest.fixture
def root():
    path = folder.root_of(uuid.uuid4(), uuid.uuid4())
    yield path
    shutil.rmtree(path.parent, ignore_errors=True)


def scripted(*steps):
    queue = list(steps)
    seen: list[str] = []

    async def ask(system, user, schema, images=None):
        # Pemeriksa independen: lolos kecuali naskah menyiapkan putusannya sendiri
        if schema is loop.VERIFY_SCHEMA:
            ask.verified.append(user)
            return ask.verdicts.pop(0) if ask.verdicts else {"ok": True, "problems": ""}
        seen.append(user)
        ask.images.append(images)
        return queue.pop(0)

    ask.seen = seen
    ask.images = []
    ask.verified = []
    ask.verdicts = []
    return ask


async def test_role_writes_runs_checks_and_hands_over_the_result(root):
    ask = scripted(
        {"action": "write", "path": "buat.py", "content": "open('hasil/a.txt','w').write('jadi')"},
        {"action": "run", "command": "python3 buat.py"},
        {"action": "read", "path": "hasil/a.txt"},
        {"action": "done", "answer": "Berkas a.txt dibuat."},
    )
    result = await loop.work(root, "Buat berkas a.txt", ask)
    assert result.ok and [p.name for p in result.files] == ["a.txt"] and result.steps == 4
    # Hasil perintah dan isi berkas kembali ke model pada giliran berikutnya
    assert "kode 0" in ask.seen[2] and "buat.py" in ask.seen[2]
    assert "(selesai): jadi" in ask.seen[3]


async def test_done_without_a_result_file_is_refused_and_paths_outside_are_rejected(root):
    ask = scripted(
        {"action": "write", "path": "../luar.txt", "content": "x"},
        {"action": "done", "answer": "selesai"},
        {"action": "fail", "reason": "tidak bisa"},
        {"action": "fail", "reason": "tidak bisa"},
    )
    result = await loop.work(root, "Buat sesuatu", ask)
    assert not result.ok and result.answer == "tidak bisa"
    assert "di luar folder kerja" in ask.seen[1] and "hasil/ masih kosong" in ask.seen[2]
    assert not (root.parent / "luar.txt").exists()


async def test_media_result_must_be_looked_at_before_done_and_the_image_reaches_the_model(root):
    Image.new("RGB", (40, 30), "red").save(root / "hasil" / "cuplikan.png")
    (root / "hasil" / "video.mp4").write_bytes(b"bukan video sungguhan")
    ask = scripted(
        {"action": "done", "answer": "Sudah jadi."},
        {"action": "lihat", "path": "hasil/cuplikan.png"},
        {"action": "done", "answer": "Sudah jadi dan diperiksa."},
    )
    result = await loop.work(root, "Buat video", ask)
    assert result.ok and result.answer == "Sudah jadi dan diperiksa."
    assert "belum diperiksa dengan dilihat" in ask.seen[1]
    # Gambar hanya menyertai giliran sesudah lihat
    assert ask.images[0] is None and ask.images[1] is None and ask.images[2]


async def test_drawing_goes_through_the_gate_and_failures_are_reported_not_raised(root):
    async def draw(prompt):
        if "gagal" in prompt:
            raise RuntimeError("kuota habis")
        return b"PNG-palsu"

    ask = scripted(
        {"action": "gambar", "prompt": "robot kertas", "path": "gambar/robot.png"},
        {"action": "gambar", "prompt": "gagal", "path": "gambar/lain.png"},
        {"action": "fail", "reason": "cukup"},
        {"action": "fail", "reason": "cukup"},
    )
    await loop.work(root, "Gambar", ask, draw=draw)
    assert (root / "gambar" / "robot.png").read_bytes() == b"PNG-palsu"
    assert "GAMBAR GAGAL: kuota habis" in ask.seen[2]


async def test_independent_checker_can_send_the_work_back(root):
    ask = scripted(
        {"action": "write", "path": "a.py", "content": "open('hasil/a.txt','w').write('satu')"},
        {"action": "run", "command": "python3 a.py"},
        {"action": "done", "answer": "Selesai, berisi tiga baris."},
        {
            "action": "write",
            "path": "a.py",
            "content": "open('hasil/a.txt','w').write('1\\n2\\n3')",
        },
        {"action": "run", "command": "python3 a.py"},
        {"action": "done", "answer": "Sekarang tiga baris."},
    )
    ask.verdicts = [{"ok": False, "problems": "Hanya satu baris."}, {"ok": True, "problems": ""}]

    result = await loop.work(root, "Buat a.txt berisi tiga baris", ask)

    assert result.ok and result.steps == 6
    assert "Hanya satu baris." in ask.seen[3]
    assert "a.txt: " in ask.verified[0] and "Selesai, berisi tiga baris." in ask.verified[0]


def test_measured_facts_include_video_duration_and_size(tmp_path):
    import struct

    from app.services.workspace import facts

    picture = tmp_path / "gambar.png"
    Image.new("RGB", (30, 20)).save(picture)

    size = picture.stat().st_size
    assert facts.describe(picture) == f"gambar.png: {size} bita, ukuran 30x20 piksel"

    def box(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(body), kind) + body

    mvhd = box(b"mvhd", b"\x00" * 12 + struct.pack(">II", 1000, 12500))
    hdlr_sound = box(b"hdlr", b"\x00" * 8 + b"soun" + b"\x00" * 4)
    trak_sound = box(b"trak", box(b"mdia", hdlr_sound))
    silent = tmp_path / "diam.mp4"
    silent.write_bytes(box(b"moov", mvhd))
    voiced = tmp_path / "bersuara.mp4"
    voiced.write_bytes(box(b"moov", mvhd + trak_sound))

    assert "durasi 12.5 detik, tanpa audio" in facts.describe(silent)
    assert "durasi 12.5 detik, dengan audio" in facts.describe(voiced)


def test_repeated_reads_keep_only_the_latest_full_and_gate_only_what_is_visible():
    history = [
        "- isi a.md (huruf 0-9 dari 9) (selesai): lama",
        "- menulis x (3 huruf)",
        "- isi a.md (huruf 0-9 dari 9) (selesai): baru",
    ]
    shown = loop._compact(history)
    assert "lama" not in shown[0] and "pembacaan yang lebih baru" in shown[0]
    assert shown[2].endswith("baru")
    # isi a.md tampak utuh di riwayat: membaca ulang ditolak; bagian lain atau berkas lain boleh
    assert loop._visible(history, {"path": "a.md"})
    assert not loop._visible(history, {"path": "a.md", "start": 4000})
    assert not loop._visible(history, {"path": "b.md"})


async def test_ganti_patches_one_unique_piece_without_rewriting(root):
    ask = scripted(
        {"action": "write", "path": "a.txt", "content": "satu\ndua\ntiga"},
        {"action": "ganti", "path": "a.txt", "lama": "dua", "baru": "DUA"},
        {"action": "ganti", "path": "a.txt", "lama": "empat", "baru": "x"},
        {"action": "read", "path": "a.txt"},
        {"action": "fail", "reason": "cukup"},
        {"action": "fail", "reason": "cukup"},
    )
    await loop.work(root, "Tambal", ask)
    assert "mengganti satu bagian" in ask.seen[2]
    assert "tidak ditemukan" in ask.seen[3]
    assert (root / "a.txt").read_text() == "satu\nDUA\ntiga"
