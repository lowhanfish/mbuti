"""
Pemeriksaan angka oleh program untuk lampiran PDF berlapis teks (kuitansi, nota, rincian biaya).

Program menghitung, model menulis: selisih nominal, salah hitung, tanggal di luar periode, dan
nomor bukti ganda dihitung dari teks PDF, lalu hasilnya diberikan kepada role sebagai bahan
("Hasil pemeriksaan program"). Role tetap yang menulis temuan dan merujuk aturan.

**Batas penting**: pembacaannya mengikuti tata letak kuitansi, nota, dan rincian yang dipakai
eksperimen SPJ (label "Uang sejumlah", "TOTAL", "JUMLAH TOTAL", "Periode kegiatan"). Dokumen
berformat lain, atau pindaian tanpa lapisan teks, tidak menghasilkan apa pun (None). Dimatikan
bawaan (`PRECHECK_NUMBERS`).
"""

import datetime
import re
from collections import Counter

import pypdfium2 as pdfium

MONTHS = {
    name: number
    for number, name in enumerate(
        [
            "januari",
            "februari",
            "maret",
            "april",
            "mei",
            "juni",
            "juli",
            "agustus",
            "september",
            "oktober",
            "november",
            "desember",
        ],
        start=1,
    )
}
DATE = re.compile(r"(\d{1,2}) ([A-Za-z]+) (\d{4})")
AMOUNT = re.compile(r"Rp\s*([\d.]+)")
ROW = re.compile(
    r"^(.+?) (\d+) ([^\s\d]\S*?) ?(?:Rp)?(\d[\d.]*) (?:Rp)?(\d[\d.]*)(?: ([A-Z]{2}-\d+))?$"
)
NUMBER = re.compile(r"^Nomor\s*:\s*(\S+)")
RECEIPT_GRACE_DAYS = 3


def rp(value: int) -> str:
    return "Rp" + f"{value:,}".replace(",", ".")


def money(text: str) -> int:
    return int(text.replace(".", ""))


def parse_date(text: str) -> datetime.date | None:
    found = DATE.search(text)
    if not found or found.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime.date(
            int(found.group(3)), MONTHS[found.group(2).lower()], int(found.group(1))
        )
    except ValueError:
        return None


def read_pdf_pages(data: bytes) -> list[str]:
    document = pdfium.PdfDocument(data)
    try:
        return [page.get_textpage().get_text_range() for page in document]
    finally:
        document.close()


def _lines(page: str) -> list[str]:
    return [line.strip() for line in page.replace("\r", "").split("\n") if line.strip()]


def check_pages(pages: list[str]) -> str | None:
    """Daftar hasil pemeriksaan; None bila lampiran bukan kuitansi, nota, dan rincian berteks."""
    receipts, proofs, details = [], [], []
    period: tuple[datetime.date, datetime.date] | None = None
    attendance_days: list[datetime.date] = []
    for page in pages:
        lines = _lines(page)
        text = " ".join(lines)
        if "KUITANSI" in lines:
            number = next((m.group(1) for line in lines if (m := NUMBER.match(line))), "")
            when = next((parse_date(x) for x in lines if x.startswith("Tanggal")), None)
            amount = next(
                (money(m.group(1)) for x in lines if (m := AMOUNT.search(x)) and "sejumlah" in x),
                None,
            )
            receipts.append(
                {"no": number, "date": when, "amount": amount, "stamp": "MATERAI" in page.upper()}
            )
        elif "RINCIAN BIAYA" in lines:
            rows = [m for line in lines if (m := ROW.match(line))]
            total = next(
                (
                    money(m.group(1))
                    for x in lines
                    if (m := AMOUNT.search(x)) and "JUMLAH TOTAL" in x
                ),
                None,
            )
            details.append({"rows": rows, "total": total})
        elif "DAFTAR HADIR" in lines:
            attendance_days += [d for line in lines if "No" in line and (d := parse_date(line))]
            attendance_days += [d for x in DATE.finditer(text) if (d := parse_date(x.group(0)))]
        elif any(line.startswith("Nomor") for line in lines) and any(
            line.startswith("TOTAL") for line in lines
        ):
            number = next((m.group(1) for line in lines if (m := NUMBER.match(line))), "")
            when = next((parse_date(x) for x in lines if x.startswith("Tanggal")), None)
            row = next((m for line in lines if (m := ROW.match(line))), None)
            total = next(
                (
                    money(m.group(1))
                    for x in lines
                    if x.startswith("TOTAL") and (m := AMOUNT.search(x))
                ),
                None,
            )
            proofs.append({"no": number, "date": when, "row": row, "total": total})
        elif any(line.startswith("Periode kegiatan") for line in lines):
            line = next(x for x in lines if x.startswith("Periode kegiatan"))
            dates = [d for m in DATE.finditer(line) if (d := parse_date(m.group(0)))]
            if len(dates) == 2:
                period = (dates[0], dates[1])
    if not (receipts and details):
        return None

    facts: list[str] = []
    problems = 0

    def say(text: str, bad: bool = True) -> None:
        nonlocal problems
        if ("SELISIH/MASALAH: " if bad else "Sesuai: ") + text in facts:
            return
        facts.append(("SELISIH/MASALAH: " if bad else "Sesuai: ") + text)
        problems += bad

    # Salah hitung pada baris nota dan rincian
    for proof in proofs:
        if proof["row"]:
            _, qty, _, price, amount, _ = proof["row"].groups()
            expected = int(qty) * money(price)
            if expected != money(amount):
                say(
                    f"Nota {proof['no']}: {qty} x {price} = {rp(expected)}, "
                    f"tertulis {rp(money(amount))}."
                )
    for detail in details:
        for row in detail["rows"]:
            name, qty, _, price, amount, ref = row.groups()
            expected = int(qty) * money(price)
            if expected != money(amount):
                say(
                    f"Rincian baris '{name}' ({ref or '-'}): {qty} x {price} = {rp(expected)}, "
                    f"tertulis {rp(money(amount))}."
                )
        written = sum(money(r.group(5)) for r in detail["rows"])
        if detail["total"] is not None and written != detail["total"]:
            say(
                f"Rincian: jumlah baris {rp(written)}, tertulis jumlah total {rp(detail['total'])}."
            )

    # Nominal antar-dokumen
    receipt = receipts[0]
    detail = details[0]
    proof_sum = sum(p["total"] or 0 for p in proofs)
    figures = {
        "Kuitansi": receipt["amount"],
        "Rincian biaya": detail["total"],
        "Jumlah seluruh nota": proof_sum or None,
    }
    known = {k: v for k, v in figures.items() if v is not None}
    if len(set(known.values())) > 1:
        say(
            "Nominal tidak sama antar-dokumen: "
            + "; ".join(f"{k} {rp(v)}" for k, v in known.items())
            + "."
        )
    elif known:
        say(
            f"Kuitansi, rincian biaya, dan jumlah nota sama: {rp(next(iter(known.values())))}.",
            bad=False,
        )
    rincian_by_ref: dict[str, int] = {}
    for row in detail["rows"]:
        if row.group(6):
            rincian_by_ref[row.group(6)] = rincian_by_ref.get(row.group(6), 0) + money(row.group(5))
    for proof in proofs:
        listed = rincian_by_ref.get(proof["no"])
        if listed is not None and proof["total"] is not None and listed != proof["total"]:
            say(f"Bukti {proof['no']}: nota {rp(proof['total'])}, pada rincian {rp(listed)}.")

    # Nomor bukti ganda
    counted = Counter(p["no"] for p in proofs if p["no"])
    for number, times in counted.items():
        if times > 1:
            say(f"Nomor nota {number} muncul {times} kali pada lampiran.")
    refs = Counter(row.group(6) for row in detail["rows"] if row.group(6))
    for number, times in refs.items():
        if times > 1:
            say(f"Nomor bukti {number} dibebankan pada {times} baris rincian.")
    if not any(t > 1 for t in counted.values()) and not any(t > 1 for t in refs.values()):
        say("Tidak ada nomor nota atau bukti yang ganda.", bad=False)

    # Tanggal terhadap periode
    if period:
        start, end = period
        outside = [p for p in proofs if p["date"] and not start <= p["date"] <= end]
        for proof in outside:
            say(
                f"Nota {proof['no']} bertanggal {proof['date'].isoformat()}, "
                f"di luar periode {start} s.d. {end}."
            )
        if receipt["date"] and receipt["date"] > end + datetime.timedelta(days=RECEIPT_GRACE_DAYS):
            say(
                f"Kuitansi bertanggal {receipt['date']}, lebih dari "
                f"{RECEIPT_GRACE_DAYS} hari setelah {end}."
            )
        late = [d for d in attendance_days if not start <= d <= end]
        for day in late:
            say(f"Daftar hadir memuat tanggal {day}, di luar periode.")
        if not outside and not late:
            say("Semua tanggal nota dan daftar hadir berada dalam periode kegiatan.", bad=False)

    # Meterai (fakta, bukan putusan)
    if receipt["amount"] is not None:
        over = receipt["amount"] > 5_000_000
        facts.append(
            f"Fakta: kuitansi {rp(receipt['amount'])} ("
            + ("di atas" if over else "tidak di atas")
            + " Rp5.000.000); tulisan meterai pada kuitansi "
            + ("ada." if receipt["stamp"] else "tidak ada.")
        )
    facts.append(
        f"Fakta: lampiran memuat {len(proofs)} nota atau bukti, {len(details)} rincian biaya, "
        f"{len(receipts)} kuitansi."
    )
    head = (
        f"{problems} hal perlu dicatat sebagai temuan."
        if problems
        else "Tidak ada selisih angka, tanggal, atau nomor ganda."
    )
    return head + "\n" + "\n".join(f"- {f}" for f in facts)
