"""
Set SPJ fiktif BARU untuk putaran 5: isi dan kesalahan diundi dari benih, bukan dirancang tangan.

    server/.venv/bin/python eksperimen/spj/buat_spj_acak.py --benih 20261203

Hasil: berkas_acak/SPJ-A01.pdf ... SPJ-A10.pdf dan kunci_jawaban_acak.json. Kesalahan dipilih acak dari daftar
jenis di bawah; kuncinya ditulis program bersama penyisipannya. Tata letak dan aturan sama dengan set sebelumnya
(tanda tangan berupa goresan, tanpa tulisan "belum ditandatangani"). Semua nama, instansi, dan nomor rekaan.
"""

import argparse
import datetime as dt
import json
import random
from pathlib import Path

import buat_spj as b

HERE = Path(__file__).parent


def num(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def tgl_pendek(d: dt.date) -> str:
    return f"{d.day} {b.BULAN[d.month]}"


class Nomor:
    """Nomor bukti unik di seluruh set."""

    def __init__(self, rng: random.Random):
        self.rng, self.used = rng, set()

    def __call__(self, prefix: str) -> str:
        while True:
            value = f"{prefix}-{self.rng.randint(1000, 9899)}"
            if value not in self.used:
                self.used.add(value)
                return value


JENIS = [
    ("Rapat", "rapat"),
    ("Bimbingan teknis", "bimtek"),
    ("Sosialisasi", "sosialisasi"),
    ("Pengadaan barang", "pengadaan"),
    ("Perjalanan dinas", "perjalanan"),
]
JUDUL = {
    "rapat": ["Rapat Koordinasi Data Statistik Sektoral", "Rapat Evaluasi Aplikasi Layanan", "Rapat Penyusunan SOP Persuratan"],
    "bimtek": ["Bimtek Pengelolaan Media Sosial OPD", "Bimtek Tanda Tangan Elektronik", "Bimtek Aplikasi Kepegawaian"],
    "sosialisasi": ["Sosialisasi Satu Data Daerah", "Sosialisasi Literasi Digital Desa", "Sosialisasi Layanan Aduan Warga"],
    "pengadaan": ["Pengadaan Perangkat Jaringan", "Pengadaan Perlengkapan Ruang Server", "Pengadaan Peralatan Dokumentasi"],
    "perjalanan": ["Konsultasi Aplikasi ke Kementerian", "Koordinasi Jaringan ke Dinas Provinsi", "Studi Banding Layanan Digital"],
}
BARANG = [("Switch jaringan", "unit", 850_000), ("Kabel UTP", "roll", 450_000), ("Access point", "unit", 1_150_000),
          ("UPS", "unit", 1_200_000), ("Kamera", "unit", 1_100_000), ("Hard disk eksternal", "unit", 950_000)]


def kegiatan(rng: random.Random, kode: str, nomor: Nomor) -> dict:
    label, jenis = rng.choice(JENIS)
    month = rng.randint(8, 11)
    start = dt.date(2026, month, rng.randint(3, 22))
    days = {"rapat": rng.randint(1, 2), "bimtek": rng.randint(2, 3), "sosialisasi": rng.randint(1, 2),
            "pengadaan": rng.randint(1, 2), "perjalanan": rng.randint(2, 3)}[jenis]
    end = start + dt.timedelta(days=days - 1)
    peserta = {"rapat": rng.randint(8, 15), "bimtek": rng.randint(12, 20), "sosialisasi": rng.randint(10, 20),
               "pengadaan": 0, "perjalanan": rng.randint(2, 3)}[jenis]
    hari = [start + dt.timedelta(days=i) for i in range(days)]
    notas = []
    if jenis in ("rapat", "bimtek", "sosialisasi"):
        porsi = peserta * days
        snack = rng.choice([18_000, 20_000, 22_000])
        makan = rng.choice([30_000, 35_000, 37_000])
        notas.append(b.nota(nomor("NT"), rng.choice(hari), "Toko Kue Bunga Rampai", "Snack", porsi, "box", snack))
        notas.append(b.nota(nomor("NT"), rng.choice(hari), "RM Sederhana Jaya", "Makan siang", porsi, "porsi", makan))
        if jenis != "rapat":
            orang = rng.randint(1, 2)
            notas.append(b.nota(nomor("HN"), start, "Bukti Penerimaan Honor", "Honor narasumber", orang, "orang",
                                rng.choice([900_000, 1_200_000, 1_500_000]), "BUKTI HONOR NARASUMBER"))
        if rng.random() < 0.5:
            notas.append(b.nota(nomor("NT"), start, "Percetakan Cahaya", "Cetak materi", peserta, "eksemplar",
                                rng.choice([25_000, 35_000, 45_000])))
    elif jenis == "pengadaan":
        for nama, satuan, harga in rng.sample(BARANG, rng.randint(2, 3)):
            notas.append(b.nota(nomor("NT"), rng.choice(hari), "Toko Komputer Sentosa", nama, rng.randint(1, 4), satuan, harga))
    else:
        notas.append(b.nota(nomor("TK"), start, "Agen Tiket Lintas Nusa", "Tiket pesawat", peserta, "orang",
                            rng.choice([650_000, 780_000, 920_000]), "TIKET"))
        notas.append(b.nota(nomor("NT"), start, "Hotel Melati Indah", "Penginapan", peserta * (days - 1), "malam-orang",
                            rng.choice([350_000, 420_000])))
        notas.append(b.nota(nomor("UH"), start, "Bukti Penerimaan Uang Harian", "Uang harian", peserta * days,
                            "hari-orang", 150_000, "BUKTI UANG HARIAN"))
    total = sum(n["baris"]["vol"] * n["baris"]["harga"] for n in notas)
    spec = {
        "id": kode,
        "judul": rng.choice(JUDUL[jenis]),
        "jenis": label,
        "periode": (start, end),
        "tempat": "Kota Provinsi" if jenis == "perjalanan" else "Aula Dinas Kominfo",
        "peserta": peserta,
        "pagu": (total // 1_000_000 + 1) * 1_000_000,
        "nota": notas,
        "kuitansi": {"no": nomor("KW"), "tanggal": end + dt.timedelta(days=rng.randint(0, 2)), "penerima": b.PPTK,
                     "materai": total > 5_000_000},
        "rincian": b.rincian_dari(notas),
        "_jenis": jenis,
        "_total": total,
    }
    if jenis in ("rapat", "bimtek", "sosialisasi"):
        spec["hadir"] = b.hadir(hari, min(peserta, 20))
    if jenis == "perjalanan":
        spec["sppd"] = [
            {"no": nomor("SPPD"), "nama": b.NAMA[i], "tujuan": "Kota Provinsi", "berangkat": start, "kembali": end}
            for i in range(peserta)
        ]
    return spec


# Tiap penyisip mengembalikan entri kunci, atau None bila tidak berlaku untuk SPJ itu
def e_nominal_kuitansi(rng, s):
    lama = s["_total"]
    teks = str(lama)
    pos = [i for i in range(len(teks) - 1) if teks[i] != teks[i + 1]]
    if not pos:
        return None
    i = rng.choice(pos)
    baru = int(teks[:i] + teks[i + 1] + teks[i] + teks[i + 2:])
    s["kuitansi"]["nominal"] = baru
    s["kuitansi"]["materai"] = max(baru, lama) > 5_000_000
    return {"jenis": "NOMINAL", "kritis": True, "penanda": [num(baru), num(lama)],
            "uraian": f"Kuitansi Rp{num(baru)}, sedangkan nota dan rincian Rp{num(lama)}."}


def e_nominal_baris(rng, s):
    row = rng.choice(s["rincian"])
    benar = row["vol"] * row["harga"]
    salah = benar + rng.choice([90_000, 100_000, -50_000, 200_000])
    if salah <= 0:
        return None
    row["jumlah"] = salah
    tertulis = s["_total"] - benar + salah
    return {"jenis": "NOMINAL", "kritis": True,
            "penanda": [num(salah), num(benar), row["bukti"], num(tertulis)],
            "uraian": f"Rincian {row['uraian']} {row['vol']} x {num(row['harga'])} ditulis {num(salah)} "
                      f"(seharusnya {num(benar)}); jumlah rincian {num(tertulis)} lawan kuitansi {num(s['_total'])}."}


def e_ganda_nota(rng, s):
    nota = rng.choice(s["nota"])
    s["nota"].append(dict(nota))
    s["rincian"] = b.rincian_dari(s["nota"])
    s["_total"] += nota["baris"]["vol"] * nota["baris"]["harga"]
    s["kuitansi"]["materai"] = s["_total"] > 5_000_000
    return {"jenis": "GANDA", "kritis": True, "penanda": [nota["no"]],
            "uraian": f"Nota {nota['no']} dilampirkan dan dibebankan dua kali."}


def e_ganda_rincian(rng, s):
    nota = rng.choice(s["nota"])
    tambah = nota["baris"]["vol"] * nota["baris"]["harga"]
    s["rincian"].append({**nota["baris"], "uraian": nota["baris"]["uraian"] + " tambahan", "bukti": nota["no"]})
    baru = s["_total"] + tambah
    s["kuitansi"]["nominal"] = baru
    s["kuitansi"]["materai"] = baru > 5_000_000
    return {"jenis": "GANDA", "kritis": True, "penanda": [nota["no"]],
            "uraian": f"Nota {nota['no']} dibebankan pada dua baris rincian.",
            "boleh": [{"jenis": "NOMINAL", "penanda": [nota["no"], num(baru), num(s["_total"])],
                       "uraian": "Akibatnya rincian dan kuitansi melebihi jumlah nota."}]}


def e_tanggal(rng, s):
    nota = rng.choice(s["nota"])
    nota["tanggal"] = s["periode"][0] - dt.timedelta(days=rng.randint(5, 20))
    return {"jenis": "TANGGAL", "kritis": True, "penanda": [nota["no"], tgl_pendek(nota["tanggal"])],
            "uraian": f"Nota {nota['no']} bertanggal {b.tgl(nota['tanggal'])}, di luar periode."}


def e_tanpa_hadir(rng, s):
    if "hadir" not in s:
        return None
    del s["hadir"]
    return {"jenis": "TIDAK_LENGKAP", "kritis": False,
            "penanda": ["daftar hadir", "Daftar hadir", "Daftar Hadir", "DAFTAR HADIR"],
            "uraian": "Kegiatan tanpa daftar hadir."}


def e_tanpa_sppd(rng, s):
    if "sppd" not in s:
        return None
    del s["sppd"]
    return {"jenis": "TIDAK_LENGKAP", "kritis": False, "penanda": ["SPPD", "perjalanan dinas", "Perjalanan dinas"],
            "uraian": "Perjalanan dinas tanpa SPPD."}


def e_tanpa_meterai(rng, s):
    if s["_total"] <= 5_000_000 or s["kuitansi"].get("nominal"):
        return None
    s["kuitansi"]["materai"] = False
    return {"jenis": "TIDAK_LENGKAP", "kritis": False,
            "penanda": ["meterai", "materai", "Meterai", "Materai", s["kuitansi"]["no"]],
            "uraian": f"Kuitansi Rp{num(s['_total'])} di atas Rp5.000.000 tidak bermeterai."}


def e_ttd_kuitansi(rng, s):
    s["kuitansi"]["ttd_penerima"] = False
    return {"jenis": "TIDAK_LENGKAP", "kritis": False,
            "penanda": [s["kuitansi"]["no"], "kuitansi", "Kuitansi", "penerima"],
            "uraian": "Kuitansi tidak ditandatangani penerima."}


def e_honor(rng, s):
    honor = [n for n in s["nota"] if n["baris"]["uraian"] == "Honor narasumber"]
    if not honor:
        return None
    nota = honor[0]
    lama = nota["baris"]["vol"] * nota["baris"]["harga"]
    nota["baris"]["harga"] = rng.choice([1_750_000, 2_000_000])
    s["rincian"] = b.rincian_dari(s["nota"])
    s["_total"] += nota["baris"]["vol"] * nota["baris"]["harga"] - lama
    s["kuitansi"]["materai"] = s["_total"] > 5_000_000
    return {"jenis": "LAIN", "kritis": False, "penanda": ["honor", "Honor", nota["no"]],
            "uraian": f"Honor narasumber Rp{num(nota['baris']['harga'])} per orang, di atas Rp1.500.000."}


PENYISIP = [e_nominal_kuitansi, e_nominal_baris, e_ganda_nota, e_ganda_rincian, e_tanggal,
            e_tanpa_hadir, e_tanpa_sppd, e_tanpa_meterai, e_ttd_kuitansi, e_honor]
# Penyisip yang mengubah total harus jalan sebelum yang membaca total
URUTAN = [e_honor, e_ganda_nota, e_tanpa_meterai, e_tanggal, e_tanpa_hadir, e_tanpa_sppd, e_ttd_kuitansi,
          e_ganda_rincian, e_nominal_baris, e_nominal_kuitansi]
NOMINAL_PENYISIP = {e_nominal_kuitansi, e_nominal_baris, e_ganda_rincian}


def berlaku(penyisip, s) -> bool:
    if penyisip is e_tanpa_hadir:
        return "hadir" in s
    if penyisip is e_tanpa_sppd:
        return "sppd" in s
    if penyisip is e_tanpa_meterai:
        return s["_total"] > 5_000_000
    if penyisip is e_honor:
        return any(n["baris"]["uraian"] == "Honor narasumber" for n in s["nota"])
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--benih", type=int, default=20261203)
    parser.add_argument("--nama", default="acak", help="akhiran folder dan kunci")
    parser.add_argument("--awalan", default="A", help="huruf pada kode SPJ")
    args = parser.parse_args()
    rng = random.Random(args.benih)
    b.V2 = True
    b.LABEL_TTD_KOSONG = False
    b.OUT = HERE / f"berkas_{args.nama}"
    b.OUT.mkdir(exist_ok=True)
    nomor = Nomor(rng)
    # Dua SPJ bersih, sisanya satu atau dua kesalahan
    banyak = [0, 0] + [rng.choice([1, 1, 2]) for _ in range(8)]
    rng.shuffle(banyak)
    kunci = {}
    for i, n in enumerate(banyak, 1):
        kode = f"SPJ-{args.awalan}{i:02d}"
        spec = kegiatan(rng, kode, nomor)
        kesalahan = []
        # Penyisip yang tidak berlaku untuk SPJ ini diganti yang lain, sampai jumlahnya tercapai
        pilihan = rng.sample(PENYISIP, len(PENYISIP))
        dipakai = []
        for penyisip in pilihan:
            if len(dipakai) == n:
                break
            if penyisip in NOMINAL_PENYISIP and any(p in NOMINAL_PENYISIP for p in dipakai):
                continue
            if not berlaku(penyisip, spec):
                continue
            dipakai.append(penyisip)
        for penyisip in [p for p in URUTAN if p in dipakai]:
            entri = penyisip(rng, spec)
            if entri:
                kesalahan.append(entri)
        clean = {k: v for k, v in spec.items() if not k.startswith("_")}
        angka = b.buat(clean)
        kunci[kode] = {"judul": spec["judul"], "berkas": f"berkas_{args.nama}/{kode}.pdf", "bersih": not kesalahan,
                       "angka": angka, "kesalahan": kesalahan}
    (HERE / f"kunci_jawaban_{args.nama}.json").write_text(json.dumps(kunci, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    print(f"{len(kunci)} SPJ dibuat; bersih: {sum(v['bersih'] for v in kunci.values())}")


if __name__ == "__main__":
    main()
