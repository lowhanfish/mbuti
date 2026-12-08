from app.services.browser.live import CLAIMS_SAVED


def test_only_claims_of_a_change_are_caught():
    for claim in (
        "Kegiatan untuk tanggal 7 berhasil ditambahkan sesuai perintah.",
        "Saya sudah mengisi kinerja harian.",
        "Data telah disimpan.",
        "Berhasil menyimpan dua kegiatan.",
    ):
        assert CLAIMS_SAVED.search(claim), claim
    for honest in (
        "Kegiatan belum berhasil ditambahkan.",
        "Tombol simpan tidak ditemukan, jadi belum ada yang diisi.",
        "Ada 2 rekomendasi kegiatan dari BKN.",
        "Saya sudah membaca halaman kinerja.",
    ):
        assert not CLAIMS_SAVED.search(honest), honest
