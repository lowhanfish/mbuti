"""
Menilai keluaran role pemeriksa terhadap kunci jawaban, sesuai DEFINISI.md.

    server/.venv/bin/python eksperimen/spj/nilai.py hasil/gemini.json

Berkas hasil: {"SPJ-01": "teks keluaran role", ...}. Penilaian murni mekanis; tidak ada penilaian bebas.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
JENIS = ("NOMINAL", "GANDA", "TANGGAL", "TIDAK_LENGKAP", "LAIN")
KRITIS = {"NOMINAL", "GANDA", "TANGGAL"}
AWAL_BUTIR = re.compile(r"^\s*(?:(?:TEMUAN\s*)?\d+\s*[\).:|-]|[-*•])\s*", re.IGNORECASE)
TANPA_TEMUAN = re.compile(r"TIDAK\s+ADA\s+TEMUAN", re.IGNORECASE)
PASAL = re.compile(r"Pasal\s*\d", re.IGNORECASE)


def butir(teks: str) -> list[str]:
    """Butir temuan: baris yang diawali nomor atau tanda daftar, berikut lanjutannya."""
    hasil: list[str] = []
    for baris in teks.splitlines():
        if not baris.strip():
            continue
        if AWAL_BUTIR.match(baris):
            hasil.append(baris.strip())
        elif hasil:
            hasil[-1] += " " + baris.strip()
    return [b for b in hasil if not TANPA_TEMUAN.search(b)]


KATA_JENIS = re.compile(r"\b(" + "|".join(JENIS) + r")\b", re.IGNORECASE)


def jenis_butir(teks: str) -> str:
    """Kata jenis (utuh) pertama pada butir; tanpa kata jenis dianggap LAIN."""
    ketemu = KATA_JENIS.search(teks)
    return ketemu.group(1).upper() if ketemu else "LAIN"


def cocok(teks: str, kesalahan: dict) -> bool:
    return any(p in teks for p in kesalahan["penanda"])


def nilai_spj(kunci_spj: dict, keluaran: str) -> dict:
    daftar = butir(keluaran)
    kesalahan = kunci_spj["kesalahan"]
    ditemukan = [False] * len(kesalahan)
    tp = fp = boleh = 0
    rincian_fp: list[str] = []
    tanpa_rujukan = 0
    for item in daftar:
        jenis = jenis_butir(item)
        kena = next(
            (i for i, k in enumerate(kesalahan) if k["jenis"] == jenis and cocok(item, k)), None
        )
        if kena is not None:
            ditemukan[kena] = True
            if not PASAL.search(item):
                tanpa_rujukan += 1
            continue
        if any(
            b["jenis"] == jenis and cocok(item, b) for k in kesalahan for b in k.get("boleh", [])
        ):
            boleh += 1
            continue
        fp += 1
        rincian_fp.append(item)
    tp = sum(ditemukan)
    terlewat = [k for k, f in zip(kesalahan, ditemukan, strict=True) if not f]
    # Butir yang menunjuk kesalahan yang sama dihitung sekali; pembagi FP memakai temuan unik
    unik = tp + fp + boleh
    membantu = not terlewat and fp == 0 and tanpa_rujukan == 0
    if kunci_spj["bersih"]:
        membantu = not daftar
    return {
        "butir": len(daftar),
        "unik": unik,
        "tp": tp,
        "fp": fp,
        "boleh": boleh,
        "terlewat": [k["uraian"] for k in terlewat],
        "kritis_terlewat": [k["uraian"] for k in terlewat if k["jenis"] in KRITIS],
        "tanpa_rujukan": tanpa_rujukan,
        "rincian_fp": rincian_fp,
        "membantu": membantu,
    }


def nilai(kunci: dict, hasil: dict[str, str]) -> dict:
    per_spj = {kode: nilai_spj(kunci[kode], hasil.get(kode, "")) for kode in kunci}
    unik = sum(r["unik"] for r in per_spj.values())
    fp = sum(r["fp"] for r in per_spj.values())
    return {
        "per_spj": per_spj,
        "ringkasan": {
            "temuan_unik": unik,
            "false_positive": fp,
            "false_positive_persen": round(100 * fp / unik, 1) if unik else 0.0,
            "spj_membantu": sum(r["membantu"] for r in per_spj.values()),
            "kritis_terlewat": sum(len(r["kritis_terlewat"]) for r in per_spj.values()),
            "terlewat_total": sum(len(r["terlewat"]) for r in per_spj.values()),
        },
    }


def ambang(ringkasan: dict) -> dict:
    return {
        "false_positive": ringkasan["false_positive_persen"] <= 10,
        "membantu": ringkasan["spj_membantu"] >= 8,
        "kritis": ringkasan["kritis_terlewat"] == 0,
    }


def main() -> None:
    nama_kunci = sys.argv[2] if len(sys.argv) > 2 else "kunci_jawaban.json"
    kunci = json.loads((HERE / nama_kunci).read_text(encoding="utf-8"))
    hasil = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    skor = nilai(kunci, hasil)
    for kode, r in skor["per_spj"].items():
        print(
            f"{kode}: butir={r['butir']} tp={r['tp']} fp={r['fp']} boleh={r['boleh']} "
            f"terlewat={len(r['terlewat'])} membantu={r['membantu']}"
        )
    print(json.dumps(skor["ringkasan"], indent=2))
    print(json.dumps(ambang(skor["ringkasan"]), indent=2))


if __name__ == "__main__":
    main()
