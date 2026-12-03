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
# Aturan contoh eksperimen (aturan_pemeriksaan.md); bukan peraturan sungguhan
STAMP_ABOVE = 5_000_000
HONOR_MAX = 1_500_000
MEAL_MAX_PER_DAY = 60_000
NEEDS_ATTENDANCE = ("rapat", "bimbingan", "bimtek", "sosialisasi")
MEAL_WORDS = ("snack", "makan", "konsumsi")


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
    kind, participants, has_attendance, has_travel_order, has_ticket = "", 0, False, False, False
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
        elif any("PERJALANAN DINAS" in line for line in lines[:3]):
            has_travel_order = True
        elif "DAFTAR HADIR" in lines:
            has_attendance = True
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
            has_ticket = has_ticket or "TIKET" in lines
        elif any(line.startswith("Periode kegiatan") for line in lines):
            kind = next(
                (x.split(":", 1)[1].strip().lower() for x in lines if x.startswith("Jenis")), ""
            )
            people = next((x for x in lines if x.startswith("Jumlah peserta")), "")
            participants = int(m.group(1)) if (m := re.search(r"(\d+)", people)) else 0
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
    # Nota bernomor sama dijumlahkan dulu: lampiran ganda sudah dilaporkan sebagai ganda di bawah
    proof_by_no: dict[str, int] = {}
    for proof in proofs:
        if proof["no"] and proof["total"] is not None:
            proof_by_no[proof["no"]] = proof_by_no.get(proof["no"], 0) + proof["total"]
    for number, total in proof_by_no.items():
        listed = rincian_by_ref.get(number)
        if listed is not None and listed != total:
            say(f"Bukti {number}: nota {rp(total)}, pada rincian {rp(listed)}.")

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

    # Kelengkapan dan batas biaya menurut aturan contoh
    if any(word in kind for word in NEEDS_ATTENDANCE) and not has_attendance:
        say(f"Kelengkapan: kegiatan jenis '{kind}' tanpa daftar hadir pada lampiran.")
    if ("perjalanan" in kind or has_ticket) and not has_travel_order:
        say("Kelengkapan: ada perjalanan dinas (tiket atau jenis kegiatan) tetapi tidak ada SPPD.")
    if receipt["amount"] is not None and receipt["amount"] > STAMP_ABOVE and not receipt["stamp"]:
        say(
            f"Kelengkapan: kuitansi {rp(receipt['amount'])} di atas {rp(STAMP_ABOVE)} "
            "tanpa meterai."
        )
    for row in detail["rows"]:
        name, qty, unit, price = row.group(1), int(row.group(2)), row.group(3), money(row.group(4))
        if "honor" in name.lower() and unit.startswith("orang") and price > HONOR_MAX:
            say(f"Batas: honor '{name}' {rp(price)} per orang, di atas {rp(HONOR_MAX)}.")
    if period and participants:
        days = (period[1] - period[0]).days + 1
        # Bukti yang dibebankan dua kali sudah dilaporkan sebagai ganda; dihitung sekali di sini
        seen_refs: set[str] = set()
        meals = 0
        for r in detail["rows"]:
            if not any(w in r.group(1).lower() for w in MEAL_WORDS):
                continue
            if r.group(6) and r.group(6) in seen_refs:
                continue
            seen_refs.add(r.group(6) or "")
            meals += money(r.group(5))
        per_day = meals // (participants * days) if meals else 0
        if per_day > MEAL_MAX_PER_DAY:
            say(
                f"Batas: konsumsi {rp(per_day)} per peserta per hari ({participants} peserta, "
                f"{days} hari), di atas {rp(MEAL_MAX_PER_DAY)}."
            )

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
