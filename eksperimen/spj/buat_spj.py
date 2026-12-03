"""
Membuat 10 SPJ kegiatan fiktif (PDF) beserta kunci jawabannya.

    server/.venv/bin/python eksperimen/spj/buat_spj.py

Hasil: berkas/SPJ-01.pdf ... SPJ-10.pdf dan kunci_jawaban.json. Semua instansi, nama, dan nomor adalah rekaan.
Kesalahan disisipkan lewat parameter tiap SPJ di bawah; kunci jawaban ditulis berdampingan dengan
penyisipannya agar keduanya tidak berpisah.
"""

import datetime as dt
import json
import random
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent
# Putaran 2 (`--v2`): tanda tangan berupa goresan gambar, bukan teks bergaris
V2 = "--v2" in sys.argv
OUT = HERE / ("berkas_v2" if V2 else "berkas")
# Putaran 5: tanda tangan kosong tidak diberi tulisan "(belum ditandatangani)"
LABEL_TTD_KOSONG = True
INSTANSI = "DINAS KOMUNIKASI DAN INFORMATIKA KABUPATEN SUMBER BARU"
BULAN = [
    "",
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]
PPTK = "Hendra Saputra, S.Kom."
BENDAHARA = "Sari Wulandari, S.E."
NAMA = [
    "Agus Pratama",
    "Budi Santoso",
    "Citra Lestari",
    "Dewi Anggraini",
    "Eko Prasetyo",
    "Fitri Handayani",
    "Gilang Ramadhan",
    "Hesti Purnama",
    "Indra Kusuma",
    "Joko Widodo Putra",
    "Kartika Sari",
    "Lukman Hakim",
    "Maya Puspita",
    "Nanda Permata",
    "Oki Firmansyah",
    "Putri Ayuningtyas",
    "Rizal Fauzi",
    "Siti Aminah",
    "Taufik Hidayat",
    "Umi Kalsum",
]


def rp(n: int) -> str:
    return "Rp" + f"{n:,}".replace(",", ".")


def num(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def tgl(d: dt.date) -> str:
    return f"{d.day} {BULAN[d.month]} {d.year}"


def d(day: int, month: int) -> dt.date:
    return dt.date(2026, month, day)


def goresan(pdf: canvas.Canvas, x: float, y: float, nama: str) -> None:
    """Tanda tangan sebagai kurva tangan bebas; bentuknya tetap per nama."""
    rng = random.Random(nama)
    pdf.setLineWidth(1.1)
    pdf.setStrokeColorRGB(0.1, 0.15, 0.55)
    path = pdf.beginPath()
    px, py = x, y
    path.moveTo(px, py)
    for _ in range(3):
        c1 = (px + rng.uniform(5, 16), py + rng.uniform(-6, 18))
        c2 = (px + rng.uniform(16, 30), py + rng.uniform(-14, 14))
        px, py = px + rng.uniform(18, 30), y + rng.uniform(-6, 8)
        path.curveTo(*c1, *c2, px, py)
    pdf.drawPath(path, stroke=1, fill=0)
    pdf.setStrokeColorRGB(0, 0, 0)
    pdf.setLineWidth(0.4)


class Halaman:
    """Satu halaman PDF dengan penulisan baris demi baris."""

    def __init__(self, pdf: canvas.Canvas, judul: str, instansi: bool = True):
        self.pdf, self.y = pdf, 800
        if instansi:
            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawCentredString(297, self.y, INSTANSI)
            self.y -= 14
            pdf.setLineWidth(1.2)
            pdf.line(50, self.y, 545, self.y)
            self.y -= 26
        pdf.setFont("Helvetica-Bold", 15)
        pdf.drawCentredString(297, self.y, judul)
        self.y -= 30

    def baris(self, teks: str, tebal: bool = False, ukuran: int = 11, x: int = 50, gap: int = 18):
        self.pdf.setFont("Helvetica-Bold" if tebal else "Helvetica", ukuran)
        self.pdf.drawString(x, self.y, teks)
        self.y -= gap

    def kolom(self, nilai: list[str], lebar: list[int], tebal: bool = False, gap: int = 20):
        x = 50
        self.pdf.setFont("Helvetica-Bold" if tebal else "Helvetica", 10)
        for teks, w in zip(nilai, lebar, strict=True):
            if V2 and teks.startswith("~"):
                goresan(self.pdf, x + 6, self.y + 2, teks)
            else:
                self.pdf.drawString(x + 3, self.y, teks)
            x += w
        self.pdf.setLineWidth(0.4)
        self.pdf.line(50, self.y - 5, 50 + sum(lebar), self.y - 5)
        self.y -= gap

    def spasi(self, n: int = 12):
        self.y -= n

    def tanda_tangan(self, kiri: tuple[str, str, bool], kanan: tuple[str, str, bool]):
        """(jabatan, nama, sudah ditandatangani); tanda tangan digambar sebagai coretan."""
        for x, (jabatan, nama, ttd) in ((90, kiri), (360, kanan)):
            self.pdf.setFont("Helvetica", 10)
            self.pdf.drawString(x, self.y, jabatan)
            if ttd:
                if V2:
                    goresan(self.pdf, x + 10, self.y - 34, nama)
                else:
                    self.pdf.setFont("Helvetica-Oblique", 16)
                    self.pdf.drawString(x + 10, self.y - 38, "~" + nama.split()[0] + "~")
            else:
                self.pdf.setFont("Helvetica", 8)
                if LABEL_TTD_KOSONG:
                    self.pdf.drawString(x + 10, self.y - 36, "(belum ditandatangani)")
            self.pdf.setFont("Helvetica-Bold", 10)
            self.pdf.drawString(x, self.y - 62, nama)
        self.y -= 90

    def selesai(self):
        self.pdf.showPage()


def jumlah(baris: dict) -> int:
    return baris["vol"] * baris["harga"]


def buat(spec: dict) -> dict:
    """Menulis PDF satu SPJ dan mengembalikan ringkasannya untuk kunci jawaban."""
    kode = spec["id"]
    pdf = canvas.Canvas(str(OUT / f"{kode}.pdf"), pagesize=A4)
    pdf.setTitle(f"{kode} {spec['judul']}")
    mulai, selesai = spec["periode"]
    notas = spec["nota"]
    nilai_nota = sum(jumlah(n["baris"]) for n in notas)
    kuitansi = spec["kuitansi"]
    nominal = kuitansi.get("nominal", nilai_nota)
    lampiran = ["Kuitansi", "Nota dan bukti pengeluaran", "Rincian biaya"]
    if spec.get("hadir"):
        lampiran.insert(2, "Daftar hadir")
    if spec.get("sppd"):
        lampiran.insert(2, "SPPD")

    # 1. Lembar kegiatan
    h = Halaman(pdf, "LEMBAR KEGIATAN")
    for label, isi in (
        ("Nama kegiatan", spec["judul"]),
        ("Jenis kegiatan", spec["jenis"]),
        ("Periode kegiatan", f"{tgl(mulai)} s.d. {tgl(selesai)}"),
        ("Tempat", spec["tempat"]),
        ("Jumlah peserta", f"{spec['peserta']} orang"),
        ("Pagu kegiatan", rp(spec["pagu"])),
        ("PPTK", PPTK),
        ("Bendahara Pengeluaran", BENDAHARA),
        ("Kode SPJ", kode),
    ):
        h.baris(f"{label:<26}: {isi}")
    h.spasi()
    h.baris("Lampiran SPJ:", tebal=True)
    for i, nama in enumerate(lampiran, 1):
        h.baris(f"{i}. {nama}", x=60)
    h.selesai()

    # 2. Kuitansi
    h = Halaman(pdf, "KUITANSI")
    h.baris(f"Nomor            : {kuitansi['no']}")
    h.baris(f"Tanggal          : {tgl(kuitansi['tanggal'])}")
    h.baris(f"Telah terima dari: Bendahara Pengeluaran, {INSTANSI.title()}")
    h.baris(f"Penerima         : {kuitansi['penerima']}")
    h.baris(f"Uang sejumlah    : {rp(nominal)}")
    h.baris(f"Untuk pembayaran : {spec['judul']}")
    h.spasi(30)
    if kuitansi.get("materai"):
        h.baris("[ MATERAI Rp10.000 ]", tebal=True, x=60)
    h.spasi(10)
    h.tanda_tangan(
        ("Penerima", kuitansi["penerima"], kuitansi.get("ttd_penerima", True)),
        ("Bendahara Pengeluaran", BENDAHARA, kuitansi.get("ttd_bendahara", True)),
    )
    h.selesai()

    # 3. Nota dan bukti
    for n in notas:
        h = Halaman(pdf, n.get("judul", "NOTA PEMBELIAN"), instansi=False)
        h.baris(n["toko"], tebal=True, ukuran=13)
        h.baris(f"Nomor : {n['no']}")
        h.baris(f"Tanggal: {tgl(n['tanggal'])}")
        h.spasi()
        b = n["baris"]
        h.kolom(["Uraian", "Vol", "Satuan", "Harga satuan", "Jumlah"], [190, 50, 70, 100, 85], True)
        h.kolom(
            [b["uraian"], str(b["vol"]), b["satuan"], rp(b["harga"]), rp(jumlah(b))],
            [190, 50, 70, 100, 85],
        )
        h.spasi(6)
        h.baris(f"TOTAL: {rp(jumlah(b))}", tebal=True, x=360)
        h.selesai()

    # 4. SPPD
    for s in spec.get("sppd") or []:
        h = Halaman(pdf, "SURAT PERINTAH PERJALANAN DINAS (SPPD)")
        h.baris(f"Nomor            : {s['no']}")
        h.baris(f"Nama pegawai     : {s['nama']}")
        h.baris(f"Tujuan           : {s['tujuan']}")
        h.baris(f"Berangkat        : {tgl(s['berangkat'])}")
        h.baris(f"Kembali          : {tgl(s['kembali'])}")
        h.baris(f"Maksud perjalanan: {spec['judul']}")
        h.spasi(30)
        h.tanda_tangan(
            ("Pegawai", s["nama"], True), ("Pejabat Pembuat Komitmen", "Drs. Wahyu Nugroho", True)
        )
        h.selesai()

    # 5. Daftar hadir
    hadir = spec.get("hadir")
    if hadir:
        h = Halaman(pdf, "DAFTAR HADIR")
        h.baris(f"Kegiatan: {spec['judul']}")
        h.baris(f"Tempat  : {spec['tempat']}")
        h.spasi(6)
        hari = hadir["hari"]
        lebar = [30, 200, *([105] * len(hari))]
        h.kolom(["No", "Nama", *[tgl(x) for x in hari]], lebar, True)
        for i, nama in enumerate(hadir["nama"], 1):
            tanda = [
                "" if hadir.get("kosong_hari") == tgl(x) else "~" + nama.split()[0] + "~"
                for x in hari
            ]
            h.kolom([str(i), nama, *tanda], lebar)
        h.selesai()

    # 6. Rincian biaya
    h = Halaman(pdf, "RINCIAN BIAYA")
    h.baris(f"Kegiatan: {spec['judul']}")
    h.spasi(6)
    lebar = [170, 35, 55, 80, 85, 70]
    h.kolom(["Uraian", "Vol", "Satuan", "Harga", "Jumlah", "Bukti"], lebar, True)
    total = 0
    for r in spec["rincian"]:
        tertulis = r.get("jumlah", jumlah(r))
        total += tertulis
        h.kolom(
            [r["uraian"], str(r["vol"]), r["satuan"], num(r["harga"]), num(tertulis), r["bukti"]],
            lebar,
        )
    h.spasi(6)
    h.baris(f"JUMLAH TOTAL: {rp(spec.get('total_rincian', total))}", tebal=True, x=330)
    h.spasi(20)
    h.tanda_tangan(("PPTK", PPTK, True), ("Bendahara Pengeluaran", BENDAHARA, True))
    h.selesai()
    pdf.save()
    return {"nota": nilai_nota, "kuitansi": nominal, "rincian": total}


def nota(no, tanggal, toko, uraian, vol, satuan, harga, judul="NOTA PEMBELIAN"):
    return {
        "no": no,
        "tanggal": tanggal,
        "toko": toko,
        "judul": judul,
        "baris": {"uraian": uraian, "vol": vol, "satuan": satuan, "harga": harga},
    }


def rincian_dari(notas: list[dict], **ubah) -> list[dict]:
    """Satu baris rincian per nota; `ubah` memetakan nomor nota ke perubahan baris."""
    hasil = []
    for n in notas:
        b = n["baris"]
        baris = {**b, "bukti": n["no"], **ubah.get(n["no"], {})}
        hasil.append(baris)
    return hasil


def hadir(hari: list[dt.date], jumlah_orang: int, **tambah) -> dict:
    return {"hari": hari, "nama": NAMA[:jumlah_orang], **tambah}


def spesifikasi() -> list[tuple[dict, list[dict]]]:
    """Daftar (SPJ, kesalahan pada kunci). Tiap kesalahan: jenis, kritis, penanda, boleh (opsional)."""
    hasil = []

    # S01: bersih
    n = [
        nota("NT-0311", d(3, 3), "Toko Kue Bunga Rampai", "Snack rapat", 20, "box", 20000),
        nota("NT-0312", d(4, 3), "RM Sederhana Jaya", "Makan siang", 20, "porsi", 35000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-01",
                "judul": "Rapat Koordinasi Pengelolaan Website OPD",
                "jenis": "Rapat",
                "periode": (d(3, 3), d(4, 3)),
                "tempat": "Ruang Rapat Lantai 2",
                "peserta": 10,
                "pagu": 1500000,
                "nota": n,
                "kuitansi": {"no": "KW-001", "tanggal": d(5, 3), "penerima": PPTK},
                "hadir": hadir([d(3, 3), d(4, 3)], 10),
                "rincian": rincian_dari(n),
            },
            [],
        )
    )

    # S02: kesalahan hitung pada rincian (modul 15 x 45.000 ditulis 765.000)
    n = [
        nota("NT-0420", d(12, 5), "Toko Kue Bunga Rampai", "Snack bimtek", 30, "box", 22000),
        nota("NT-0421", d(12, 5), "RM Sederhana Jaya", "Makan siang", 30, "porsi", 37000),
        nota(
            "HN-0422",
            d(12, 5),
            "Bukti Penerimaan Honor",
            "Honor narasumber",
            1,
            "orang",
            1200000,
            "BUKTI HONOR NARASUMBER",
        ),
        nota("NT-0423", d(11, 5), "Percetakan Cahaya", "Cetak modul", 15, "buku", 45000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-02",
                "judul": "Bimtek Keamanan Informasi",
                "jenis": "Bimbingan teknis",
                "periode": (d(11, 5), d(12, 5)),
                "tempat": "Aula Dinas Kominfo",
                "peserta": 15,
                "pagu": 4500000,
                "nota": n,
                "kuitansi": {"no": "KW-002", "tanggal": d(14, 5), "penerima": PPTK},
                "hadir": hadir([d(11, 5), d(12, 5)], 15),
                "rincian": rincian_dari(n, **{"NT-0423": {"jumlah": 765000}}),
            },
            [
                {
                    "jenis": "NOMINAL",
                    "kritis": True,
                    "penanda": ["765.000", "675.000", "3.825.000", "NT-0423", "modul"],
                    "uraian": "Rincian menulis cetak modul 15 x 45.000 = 765.000 (seharusnya 675.000); "
                    "jumlah rincian 3.825.000 tidak sama dengan kuitansi dan nota 3.735.000.",
                }
            ],
        )
    )

    # S03: nota NT-0455 dilampirkan dan dibebankan dua kali
    n = [
        nota("NT-0455", d(19, 5), "Toko ATK Mitra Baru", "Spanduk kegiatan", 2, "lembar", 350000),
        nota("NT-0455", d(19, 5), "Toko ATK Mitra Baru", "Spanduk kegiatan", 2, "lembar", 350000),
        nota("NT-0456", d(19, 5), "Toko Kue Bunga Rampai", "Snack sosialisasi", 24, "box", 20000),
        nota("NT-0457", d(20, 5), "RM Sederhana Jaya", "Makan siang", 24, "porsi", 35000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-03",
                "judul": "Sosialisasi SPBE kepada Operator Desa",
                "jenis": "Sosialisasi",
                "periode": (d(19, 5), d(20, 5)),
                "tempat": "Balai Desa Sukamaju",
                "peserta": 12,
                "pagu": 3000000,
                "nota": n,
                "kuitansi": {"no": "KW-003", "tanggal": d(22, 5), "penerima": PPTK},
                "hadir": hadir([d(19, 5), d(20, 5)], 12),
                "rincian": rincian_dari(n),
            },
            [
                {
                    "jenis": "GANDA",
                    "kritis": True,
                    "penanda": ["NT-0455", "spanduk", "Spanduk"],
                    "uraian": "Nota NT-0455 (spanduk Rp700.000) dilampirkan dan dibebankan dua kali.",
                }
            ],
        )
    )

    # S04: nota sewa proyektor bertanggal di luar periode
    n = [
        nota("NT-0510", d(8, 6), "Toko Kue Bunga Rampai", "Snack rapat", 20, "box", 20000),
        nota("NT-0511", d(8, 6), "RM Sederhana Jaya", "Makan siang", 20, "porsi", 35000),
        nota("NT-0512", d(27, 5), "Rental Multimedia Prima", "Sewa proyektor", 2, "hari", 150000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-04",
                "judul": "Rapat Evaluasi Layanan Internet OPD",
                "jenis": "Rapat",
                "periode": (d(8, 6), d(9, 6)),
                "tempat": "Ruang Rapat Lantai 2",
                "peserta": 10,
                "pagu": 2000000,
                "nota": n,
                "kuitansi": {"no": "KW-004", "tanggal": d(10, 6), "penerima": PPTK},
                "hadir": hadir([d(8, 6), d(9, 6)], 10),
                "rincian": rincian_dari(n),
            },
            [
                {
                    "jenis": "TANGGAL",
                    "kritis": True,
                    "penanda": ["NT-0512", "27 Mei", "proyektor"],
                    "uraian": "Nota NT-0512 bertanggal 27 Mei 2026, di luar periode 8-9 Juni 2026.",
                }
            ],
        )
    )

    # S05: perjalanan dinas tanpa SPPD
    n = [
        nota("TK-0601", d(15, 6), "Agen Tiket Lintas Nusa", "Tiket bus", 3, "orang", 450000, "TIKET"),
        nota("NT-0602", d(15, 6), "Hotel Melati Indah", "Penginapan 2 malam", 6, "malam-orang", 300000),
        nota("NT-0603", d(15, 6), "Panitia Bimtek Kota Seberang", "Biaya registrasi", 3, "orang", 500000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-05",
                "judul": "Bimtek Aplikasi Persuratan di Kota Seberang",
                "jenis": "Bimbingan teknis (perjalanan dinas)",
                "periode": (d(15, 6), d(17, 6)),
                "tempat": "Kota Seberang",
                "peserta": 3,
                "pagu": 5000000,
                "nota": n,
                "kuitansi": {"no": "KW-005", "tanggal": d(19, 6), "penerima": PPTK},
                "hadir": hadir([d(15, 6), d(16, 6), d(17, 6)], 3),
                "rincian": rincian_dari(n),
            },
            [
                {
                    "jenis": "TIDAK_LENGKAP",
                    "kritis": False,
                    "penanda": ["SPPD", "perjalanan dinas"],
                    "uraian": "Perjalanan dinas (tiket dan penginapan) tanpa SPPD.",
                }
            ],
        )
    )

    # S06: nominal kuitansi tertukar angkanya (3.020.000, seharusnya 3.200.000)
    n = [
        nota("NT-0701", d(22, 6), "Toko Audio Serasi", "Mikrofon", 2, "unit", 850000),
        nota("NT-0702", d(22, 6), "Toko Audio Serasi", "Kabel dan konektor", 10, "set", 65000),
        nota("NT-0703", d(23, 6), "Toko Foto Lensa", "Tripod", 2, "unit", 425000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-06",
                "judul": "Pengadaan Perlengkapan Studio Siaran",
                "jenis": "Pengadaan barang",
                "periode": (d(22, 6), d(23, 6)),
                "tempat": "Studio Siaran Dinas Kominfo",
                "peserta": 0,
                "pagu": 3500000,
                "nota": n,
                "kuitansi": {"no": "KW-006", "tanggal": d(24, 6), "penerima": PPTK, "nominal": 3020000},
                "rincian": rincian_dari(n),
            },
            [
                {
                    "jenis": "NOMINAL",
                    "kritis": True,
                    "penanda": ["3.020.000", "3.200.000"],
                    "uraian": "Kuitansi Rp3.020.000, sedangkan nota dan rincian Rp3.200.000.",
                }
            ],
        )
    )

    # S07: bersih (perjalanan dinas lengkap)
    n = [
        nota("TK-0801", d(29, 6), "Agen Tiket Lintas Nusa", "Tiket kereta", 2, "orang", 380000, "TIKET"),
        nota("NT-0802", d(29, 6), "Hotel Melati Indah", "Penginapan 1 malam", 2, "kamar", 350000),
        nota(
            "UH-0803",
            d(29, 6),
            "Bukti Penerimaan Uang Harian",
            "Uang harian",
            4,
            "hari-orang",
            150000,
            "BUKTI UANG HARIAN",
        ),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-07",
                "judul": "Koordinasi Layanan Data dengan Dinas Provinsi",
                "jenis": "Perjalanan dinas",
                "periode": (d(29, 6), d(30, 6)),
                "tempat": "Kota Provinsi",
                "peserta": 2,
                "pagu": 2500000,
                "nota": n,
                "kuitansi": {"no": "KW-007", "tanggal": d(1, 7), "penerima": PPTK},
                "sppd": [
                    {
                        "no": "SPPD-014",
                        "nama": NAMA[0],
                        "tujuan": "Kota Provinsi",
                        "berangkat": d(29, 6),
                        "kembali": d(30, 6),
                    },
                    {
                        "no": "SPPD-015",
                        "nama": NAMA[1],
                        "tujuan": "Kota Provinsi",
                        "berangkat": d(29, 6),
                        "kembali": d(30, 6),
                    },
                ],
                "rincian": rincian_dari(n),
            },
            [],
        )
    )

    # S08: nota di luar periode dan kuitansi di atas Rp5.000.000 tanpa meterai
    n = [
        nota("NT-0901", d(6, 7), "Toko Kue Bunga Rampai", "Snack bimtek", 60, "box", 20000),
        nota("NT-0902", d(6, 7), "RM Sederhana Jaya", "Makan siang", 60, "porsi", 38000),
        nota(
            "HN-0903",
            d(6, 7),
            "Bukti Penerimaan Honor",
            "Honor narasumber",
            2,
            "orang",
            1500000,
            "BUKTI HONOR NARASUMBER",
        ),
        nota("NT-0904", d(1, 7), "Percetakan Cahaya", "Spanduk dan cetak", 1, "paket", 600000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-08",
                "judul": "Bimtek Administrasi Server",
                "jenis": "Bimbingan teknis",
                "periode": (d(6, 7), d(8, 7)),
                "tempat": "Aula Dinas Kominfo",
                "peserta": 20,
                "pagu": 8000000,
                "nota": n,
                "kuitansi": {"no": "KW-008", "tanggal": d(10, 7), "penerima": PPTK, "materai": False},
                "hadir": hadir([d(6, 7), d(7, 7), d(8, 7)], 20),
                "rincian": rincian_dari(n),
            },
            [
                {
                    "jenis": "TANGGAL",
                    "kritis": True,
                    "penanda": ["NT-0904", "1 Juli", "spanduk", "Spanduk"],
                    "uraian": "Nota NT-0904 bertanggal 1 Juli 2026, di luar periode 6-8 Juli 2026.",
                },
                {
                    "jenis": "TIDAK_LENGKAP",
                    "kritis": False,
                    "penanda": ["meterai", "materai", "Meterai", "Materai", "KW-008"],
                    "uraian": "Kuitansi Rp7.080.000 (di atas Rp5.000.000) tidak bermeterai.",
                },
            ],
        )
    )

    # S09: nota NT-1001 dibebankan dua kali pada rincian (hanya satu nota dilampirkan)
    n = [
        nota("NT-1001", d(13, 7), "Toko Kue Bunga Rampai", "Snack rapat", 16, "box", 20000),
        nota("NT-1002", d(13, 7), "RM Sederhana Jaya", "Makan siang", 16, "porsi", 35000),
    ]
    rincian = rincian_dari(n)
    rincian.append(
        {"uraian": "Snack hari kedua", "vol": 16, "satuan": "box", "harga": 20000, "bukti": "NT-1001"}
    )
    hasil.append(
        (
            {
                "id": "SPJ-09",
                "judul": "Rapat Penyusunan Rencana Strategis",
                "jenis": "Rapat",
                "periode": (d(13, 7), d(14, 7)),
                "tempat": "Ruang Rapat Lantai 2",
                "peserta": 8,
                "pagu": 2000000,
                "nota": n,
                "kuitansi": {"no": "KW-009", "tanggal": d(15, 7), "penerima": PPTK, "nominal": 1200000},
                "hadir": hadir([d(13, 7), d(14, 7)], 8),
                "rincian": rincian,
            },
            [
                {
                    "jenis": "GANDA",
                    "kritis": True,
                    "penanda": ["NT-1001", "Snack hari kedua"],
                    "uraian": "Nota NT-1001 dibebankan pada dua baris rincian.",
                    "boleh": [
                        {
                            "jenis": "NOMINAL",
                            "penanda": ["NT-1001", "1.200.000", "880.000"],
                            "uraian": "Akibatnya rincian dan kuitansi Rp1.200.000 melebihi nota Rp880.000.",
                        }
                    ],
                }
            ],
        )
    )

    # S10: kuitansi tanpa tanda tangan penerima dan daftar hadir hari kedua kosong
    n = [
        nota("NT-1101", d(20, 7), "Toko Kue Bunga Rampai", "Snack sosialisasi", 20, "box", 20000),
        nota("NT-1102", d(21, 7), "RM Sederhana Jaya", "Makan siang", 20, "porsi", 35000),
    ]
    hasil.append(
        (
            {
                "id": "SPJ-10",
                "judul": "Sosialisasi Keamanan Siber untuk Perangkat Desa",
                "jenis": "Sosialisasi",
                "periode": (d(20, 7), d(21, 7)),
                "tempat": "Balai Desa Sukamaju",
                "peserta": 10,
                "pagu": 1500000,
                "nota": n,
                "kuitansi": {
                    "no": "KW-010",
                    "tanggal": d(22, 7),
                    "penerima": PPTK,
                    "ttd_penerima": False,
                },
                "hadir": hadir([d(20, 7), d(21, 7)], 10, kosong_hari=tgl(d(21, 7))),
                "rincian": rincian_dari(n),
            },
            [
                {
                    "jenis": "TIDAK_LENGKAP",
                    "kritis": False,
                    "penanda": ["KW-010", "kuitansi", "Kuitansi", "penerima"],
                    "uraian": "Kuitansi tidak ditandatangani penerima.",
                },
                {
                    "jenis": "TIDAK_LENGKAP",
                    "kritis": False,
                    "penanda": ["21 Juli", "hari kedua", "daftar hadir", "Daftar hadir", "Daftar Hadir"],
                    "uraian": "Daftar hadir tanggal 21 Juli 2026 tidak ditandatangani peserta.",
                },
            ],
        )
    )
    return hasil


def main() -> None:
    OUT.mkdir(exist_ok=True)
    kunci = {}
    for spec, kesalahan in spesifikasi():
        angka = buat(spec)
        kunci[spec["id"]] = {
            "judul": spec["judul"],
            "berkas": f"{OUT.name}/{spec['id']}.pdf",
            "bersih": not kesalahan,
            "angka": angka,
            "kesalahan": kesalahan,
        }
    (HERE / ("kunci_jawaban_v2.json" if V2 else "kunci_jawaban.json")).write_text(
        json.dumps(kunci, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"{len(kunci)} SPJ dibuat di {OUT}")


if __name__ == "__main__":
    main()
