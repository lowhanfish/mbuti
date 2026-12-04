"""Pengingat keputusan dalam diskusi hanya sesekali, tidak di setiap balasan."""

from types import SimpleNamespace

from app.services.wa import diskusi


def out(body: str):
    return SimpleNamespace(direction="out", body=body)


def test_reminder_only_when_not_said_lately():
    asked = out("Boleh lanjut? #SETUJU-K004")
    chat = [out("*Kyo:* jawaban"), SimpleNamespace(direction="in", body="tanya")]
    assert not diskusi._needs_reminder([asked, *chat], "K004")
    assert diskusi._needs_reminder([asked, *chat * 4], "K004")
    reminded = out("_K004 masih menunggu keputusan Anda._")
    assert not diskusi._needs_reminder([*chat * 4, reminded], "K004")
