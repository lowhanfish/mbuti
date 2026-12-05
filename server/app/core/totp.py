"""TOTP (RFC 6238) untuk verifikasi dua langkah dan kunci authenticator di brankas."""

import base64
import binascii
import hashlib
import hmac
import secrets
import struct
from dataclasses import dataclass
from urllib.parse import parse_qs, quote, urlsplit

PERIOD = 30
DIGITS = 6
# Putaran sebelum dan sesudah yang masih diterima, untuk jam ponsel yang sedikit meleset
WINDOW = 1
ALGORITHMS = {"SHA1": hashlib.sha1, "SHA256": hashlib.sha256, "SHA512": hashlib.sha512}
# 80 bit, batas terkecil yang lazim dipakai aplikasi
MIN_SECRET_BYTES = 10
MAX_SECRET_BYTES = 128
BAD_KEY = (
    "Kunci authenticator tidak dikenal. Tempel kunci huruf dan angka, alamat otpauth://, atau "
    "hasil ekspor Google Authenticator (otpauth-migration://)."
)


@dataclass(frozen=True)
class TotpKey:
    # Base32 huruf besar tanpa isian "="
    secret: str
    digits: int = DIGITS
    period: int = PERIOD
    algorithm: str = "SHA1"

    def code_at(self, timestamp: float) -> str:
        return self.code_for_step(int(timestamp // self.period))

    def code_for_step(self, step: int) -> str:
        digest = hmac.new(
            _decode(self.secret), struct.pack(">Q", step), ALGORITHMS[self.algorithm]
        ).digest()
        offset = digest[-1] & 0x0F
        number = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
        return str(number % 10**self.digits).zfill(self.digits)

    def seconds_left(self, timestamp: float) -> int:
        return self.period - int(timestamp) % self.period

    def matching_step(self, code: str, timestamp: float) -> int | None:
        """Putaran yang cocok dengan kode, atau None."""
        current = int(timestamp // self.period)
        found = None
        # Semua putaran diperiksa agar lama jawabannya tidak bergantung pada posisinya
        for step in range(current - WINDOW, current + WINDOW + 1):
            if hmac.compare_digest(self.code_for_step(step), code):
                found = step
        return found


def _decode(secret: str) -> bytes:
    return base64.b32decode(secret + "=" * (-len(secret) % 8))


def _clean_secret(value: str) -> str:
    secret = "".join(value.split()).replace("-", "").rstrip("=").upper()
    try:
        size = len(_decode(secret))
    except (binascii.Error, ValueError):
        raise ValueError(BAD_KEY) from None
    if not MIN_SECRET_BYTES <= size <= MAX_SECRET_BYTES:
        raise ValueError(BAD_KEY)
    return secret


def generate_key() -> TotpKey:
    return TotpKey(base64.b32encode(secrets.token_bytes(20)).decode().rstrip("="))


# Ekspor Google Authenticator ("Transfer kode"): enum di pesan OtpParameters
MIGRATION_ALGORITHMS = {0: "SHA1", 1: "SHA1", 2: "SHA256", 3: "SHA512"}
MIGRATION_DIGITS = {0: 6, 1: 6, 2: 8}
MIGRATION_TOTP = 2
MIGRATION_PREFIX = "otpauth-migration://"


def _fields(data: bytes) -> list[tuple[int, int | bytes]]:
    """Isi satu pesan protobuf: (nomor kolom, nilai). Hanya varint dan panjang-tertentu."""
    fields, pos = [], 0

    def varint() -> int:
        nonlocal pos
        result = shift = 0
        while True:
            if pos >= len(data) or shift > 63:
                raise ValueError(BAD_KEY)
            byte = data[pos]
            pos += 1
            result |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return result
            shift += 7

    while pos < len(data):
        tag = varint()
        number, kind = tag >> 3, tag & 7
        if kind == 0:
            fields.append((number, varint()))
        elif kind == 2:
            size = varint()
            if pos + size > len(data):
                raise ValueError(BAD_KEY)
            fields.append((number, data[pos : pos + size]))
            pos += size
        else:
            raise ValueError(BAD_KEY)
    return fields


def _from_migration(value: str) -> TotpKey:
    """
    Alamat `otpauth-migration://offline?data=...` dari ekspor Google Authenticator. Hanya satu
    akun TOTP yang diterima, agar kunci aplikasi lain tidak ikut tersimpan.
    """
    try:
        raw = parse_qs(urlsplit(value).query).get("data", [""])[0]
        payload = base64.b64decode(raw + "=" * (-len(raw) % 4), validate=False)
    except (binascii.Error, ValueError):
        raise ValueError(BAD_KEY) from None
    accounts = [dict(_fields(v)) for n, v in _fields(payload) if n == 1 and isinstance(v, bytes)]
    if len(accounts) != 1:
        names = ", ".join(
            str(a.get(2, b"").decode(errors="replace")) or "tanpa nama" for a in accounts
        )
        raise ValueError(
            f"Ekspor ini berisi {len(accounts)} akun ({names}). Ekspor ulang dan pilih hanya "
            "akun aplikasi ini."
            if accounts
            else BAD_KEY
        )
    account = accounts[0]
    if account.get(6, MIGRATION_TOTP) != MIGRATION_TOTP:
        raise ValueError("Akun ini memakai kode berurutan (HOTP), bukan kode berwaktu (TOTP).")
    secret = account.get(1)
    algorithm = MIGRATION_ALGORITHMS.get(account.get(4, 0))
    digits = MIGRATION_DIGITS.get(account.get(5, 0))
    if not isinstance(secret, bytes) or algorithm is None or digits is None:
        raise ValueError(BAD_KEY)
    return TotpKey(_clean_secret(base64.b32encode(secret).decode()), digits, PERIOD, algorithm)


def parse_key(value: str) -> TotpKey:
    """
    Kunci dari aplikasi tujuan: base32, alamat `otpauth://totp/...`, atau ekspor Google
    Authenticator `otpauth-migration://...` berisi satu akun.
    """
    value = value.strip()
    if value.lower().startswith(MIGRATION_PREFIX):
        return _from_migration(value)
    if not value.lower().startswith("otpauth://"):
        return TotpKey(_clean_secret(value))
    try:
        parts = urlsplit(value)
        query = {k.lower(): v[0] for k, v in parse_qs(parts.query).items()}
        digits = int(query.get("digits", DIGITS))
        period = int(query.get("period", PERIOD))
    except ValueError:
        raise ValueError(BAD_KEY) from None
    algorithm = query.get("algorithm", "SHA1").upper()
    if (
        parts.netloc.lower() != "totp"
        or digits not in (6, 7, 8)
        or not 15 <= period <= 120
        or algorithm not in ALGORITHMS
    ):
        raise ValueError(BAD_KEY)
    return TotpKey(_clean_secret(query.get("secret", "")), digits, period, algorithm)


def otpauth_url(key: TotpKey, account: str, issuer: str) -> str:
    label = quote(f"{issuer}:{account}", safe=":@")
    return (
        f"otpauth://totp/{label}?secret={key.secret}&issuer={quote(issuer)}"
        f"&algorithm={key.algorithm}&digits={key.digits}&period={key.period}"
    )
