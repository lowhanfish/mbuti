"""Aplikasi uji coba untuk tugas otomatis: masuk dengan kode, kolom wajib ditolak, simpan, hapus."""

import time

import httpx

from app.core.totp import TotpKey
from scripts import aplikasi_uji_kegiatan as uji


def test_sign_in_save_reject_and_delete(tmp_path):
    with uji.TestApp(port=0, data=tmp_path / "kegiatan.json") as app:
        with httpx.Client(base_url=app.url, follow_redirects=True) as web:
            page = web.post("/masuk", data={"username": uji.USERNAME, "password": uji.PASSWORD})
            assert "Kode Authenticator" in page.text
            code = TotpKey(uji.TOTP_SECRET).code_at(time.time())
            page = web.post("/kode", data={"kode": code})
            assert "Belum ada kegiatan" in page.text

            date = "2026-12-11"
            empty = web.post("/simpan", data={"tanggal": date, "uraian": "(Uji Coba) Rapat"})
            assert empty.status_code == 422 and "Wajib diisi." in empty.text
            assert 'value="(Uji Coba) Rapat"' in empty.text  # isian tidak hilang

            entry = {
                "tanggal": date,
                "uraian": "(Uji Coba) Rapat",
                "jam_mulai": "07:30",
                "jam_selesai": "12:00",
                "realisasi": "1",
                "satuan": "Laporan",
                "bukti": "https://contoh.id/bukti",
            }
            page = web.post("/simpan", data=entry)
            assert "Kegiatan tersimpan." in page.text and "total 4 jam 30 menit" in page.text
            item = app.store.on(date)[0]
            page = web.post("/hapus", data={"id": item["id"], "tanggal": date})
            assert app.store.on(date) == [] and "Belum ada kegiatan" in page.text


def test_end_must_follow_start():
    found = uji.problems({"jam_mulai": "13:00", "jam_selesai": "12:00", "realisasi": "0"})
    assert found["jam_selesai"].startswith("Jam selesai") and "positif" in found["realisasi"]
