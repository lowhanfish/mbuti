"""
Sumber data dari alamat luar yang ditulis orang (perintah, aturan, catatan, manual). Program yang
mengambil, hanya GET tanpa cookie dan tanpa login, sehingga sumbernya tidak mungkin berubah.
Role sendiri yang memutuskan kapan dan alamat mana yang diambil (mis. bentuk ekspor sebuah
tautan); program hanya menjaga host-nya tertulis oleh orang dan alamatnya publik.
"""

import html
import io
import re
from urllib.parse import urljoin, urlsplit

import httpx
from openpyxl import load_workbook

from app.services.browser import network

MAX_BYTES = 2_000_000
# Isi yang diberikan kepada role
MAX_CHARS = 20_000
MAX_REDIRECTS = 5
TIMEOUT_SECONDS = 20
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
HYPERLINK = re.compile(r'^=\s*HYPERLINK\(\s*"([^"]+)"', re.IGNORECASE)
TEXTUAL = ("text/", "application/json", "application/xml", "application/csv")


class SourceError(Exception):
    """Sumber tidak bisa diambil; pesannya untuk role."""


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def trusted_hosts(texts: list[str], pattern: re.Pattern) -> set[str]:
    return {host_of(found) for text in texts for found in pattern.findall(text)} - {""}


async def _check_public(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise SourceError("Alamat harus diawali http:// atau https://.")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    addresses = await network.resolve(parts.hostname, port)
    if addresses is None:
        raise SourceError(f"Nama host {parts.hostname} tidak ditemukan.")
    if not all(network.is_public(a) for a in addresses):
        raise SourceError("Alamat jaringan internal tidak boleh diambil.")


def _as_text(body: str, kind: str) -> str:
    if "html" not in kind:
        return body
    body = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", body)
    body = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d)>", "\n", body)
    body = re.sub(r"(?i)</t[dh]>", " | ", body)
    body = html.unescape(re.sub(r"<[^>]+>", " ", body))
    lines = (" ".join(line.split()) for line in body.splitlines())
    return "\n".join(line for line in lines if line)


def sheet_text(data: bytes) -> str:
    """
    Lembar kerja Excel sebagai teks: satu baris per baris, sel dipisah " | ". Tautan di balik
    tulisan (rumus HYPERLINK atau tautan sel) ikut ditulis: "tulisan <alamat>".
    """
    try:
        values = load_workbook(io.BytesIO(data), data_only=True, read_only=False)
        formulas = load_workbook(io.BytesIO(data), data_only=False, read_only=False)
    except Exception as exc:
        raise SourceError("Berkas lembar kerja tidak bisa dibuka.") from exc
    parts: list[str] = []
    for name in values.sheetnames:
        shown, raw = values[name], formulas[name]
        lines = []
        for row in shown.iter_rows():
            cells = []
            for cell in row:
                value = cell.value
                if isinstance(value, float) and value.is_integer():
                    value = int(value)
                text = "" if value is None else " ".join(str(value).split())
                formula = raw[cell.coordinate].value
                found = HYPERLINK.match(formula) if isinstance(formula, str) else None
                link = found.group(1) if found else (cell.hyperlink and cell.hyperlink.target)
                if link:
                    text = f"{text} <{link}>".strip()
                cells.append(text)
            while cells and not cells[-1]:
                cells.pop()
            if any(cells):
                lines.append(" | ".join(cells))
        if lines:
            parts.append(f"# Lembar {name}\n" + "\n".join(lines))
    return "\n\n".join(parts)


async def fetch(url: str, hosts: set[str]) -> str:
    """Teks sumber, atau `SourceError`. Pengalihan diikuti selama tujuannya publik."""
    if host_of(url) not in hosts:
        raise SourceError(
            "Host alamat itu tidak tertulis di perintah, aturan, catatan, atau manual."
        )
    async with httpx.AsyncClient(
        follow_redirects=False, timeout=TIMEOUT_SECONDS, headers={"User-Agent": "MBUTI"}
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            await _check_public(url)
            async with client.stream("GET", url) as response:
                if response.is_redirect:
                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                if response.status_code in (401, 403):
                    raise SourceError(
                        f"Sumber meminta login (kode {response.status_code}): belum dibagikan "
                        "untuk umum. Katakan terus terang kepada pemilik; jangan mengarang isinya."
                    )
                if response.status_code >= 400:
                    raise SourceError(f"Sumber menjawab dengan kode {response.status_code}.")
                kind = response.headers.get("content-type", "").lower()
                sheet = kind.startswith(XLSX)
                if not sheet and not kind.startswith(TEXTUAL):
                    raise SourceError(f"Jenis isi {kind or 'tidak dikenal'} tidak bisa dibaca.")
                data = b""
                async for chunk in response.aiter_bytes():
                    data += chunk
                    if len(data) > MAX_BYTES:
                        raise SourceError("Sumber terlalu besar.")
                if sheet:
                    return sheet_text(data)[:MAX_CHARS]
                text = _as_text(data.decode(response.encoding or "utf-8", "replace"), kind)
                # Halaman masuk akun yang dijawab 200
                if "html" in kind and re.search(r"(?i)\b(sign in|log in|login)\b", text[:2000]):
                    if len(text) < 3000:
                        raise SourceError(
                            "Sumber menampilkan halaman masuk akun: belum dibagikan untuk umum."
                        )
                return text[:MAX_CHARS]
    raise SourceError("Terlalu banyak pengalihan.")
