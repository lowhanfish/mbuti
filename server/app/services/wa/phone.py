"""Penyeragaman nomor telepon: angka saja dengan kode negara."""

import re

from app.core.config import settings


class InvalidPhone(ValueError):
    pass


def normalize(raw: str) -> str:
    """`0812-3456-7890`, `+62 812...`, dan `62812...@s.whatsapp.net` menjadi `62812...`."""
    text = raw.split("@", 1)[0].strip()
    digits = re.sub(r"\D", "", text)
    if text.startswith("+") or digits.startswith("00"):
        digits = digits.removeprefix("00")
    elif digits.startswith("0"):
        digits = settings.WA_DEFAULT_COUNTRY_CODE + digits[1:]
    if not 8 <= len(digits) <= 15:
        raise InvalidPhone("Nomor tidak valid. Tulis dengan kode negara, mis. 6281234567890.")
    return digits


def masked(phone: str) -> str:
    return f"{phone[:4]}…{phone[-3:]}" if len(phone) > 8 else phone
