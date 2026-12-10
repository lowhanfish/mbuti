"""Sumber data dari alamat luar: baca saja, host tertulis orang, alamat publik."""

import io

import httpx
import pytest

from app.services.browser import sources
from app.services.browser.live import ADDRESS

SHEET = "https://docs.google.com/spreadsheets/d/abc/edit#gid=0"
EXPORT = "https://docs.google.com/spreadsheets/d/abc/export?format=csv&gid=0"
HOSTS = sources.trusted_hosts([f"Isi kinerja dari {SHEET} ya"], ADDRESS)


@pytest.fixture
def web(monkeypatch):
    replies: dict[str, httpx.Response] = {}
    addresses = {"docs.google.com": ["142.250.4.100"], "cdn.example.com": ["93.184.216.34"]}

    async def resolve(host, port):
        return addresses.get(host, ["10.0.0.5"])

    real = httpx.AsyncClient

    def client(**kwargs):
        def handle(request):
            return replies.get(str(request.url), httpx.Response(404))

        return real(transport=httpx.MockTransport(handle), **kwargs)

    monkeypatch.setattr(sources.network, "resolve", resolve)
    monkeypatch.setattr(sources.httpx, "AsyncClient", client)
    return replies


async def test_a_public_csv_is_read_through_redirects(web):
    web[EXPORT] = httpx.Response(307, headers={"location": "https://cdn.example.com/f.csv"})
    web["https://cdn.example.com/f.csv"] = httpx.Response(
        200, text="Tanggal,Kegiatan\n10/12/2026,Rapat", headers={"content-type": "text/csv"}
    )
    assert "Rapat" in await sources.fetch(EXPORT, HOSTS)


async def test_a_host_not_written_by_a_person_is_refused(web):
    with pytest.raises(sources.SourceError, match="tidak tertulis"):
        await sources.fetch("https://cdn.example.com/f.csv", HOSTS)


async def test_a_private_sheet_is_reported_not_invented(web):
    web[EXPORT] = httpx.Response(401, text="<html>Sign in</html>")
    with pytest.raises(sources.SourceError, match="login"):
        await sources.fetch(EXPORT, HOSTS)


async def test_a_redirect_into_the_internal_network_is_refused(web):
    web[EXPORT] = httpx.Response(302, headers={"location": "http://intranet.local/rahasia"})
    with pytest.raises(sources.SourceError, match="internal"):
        await sources.fetch(EXPORT, HOSTS)


async def test_html_becomes_plain_text(web):
    web[SHEET.split("#")[0]] = httpx.Response(
        200,
        text="<html><script>x=1</script><table><tr><td>A</td><td>B</td></tr></table></html>"
        + "isi " * 1000,
        headers={"content-type": "text/html"},
    )
    text = await sources.fetch(SHEET.split("#")[0], HOSTS)
    assert "A | B" in text and "x=1" not in text


def test_a_workbook_keeps_the_links_behind_cell_text():
    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.append(["No", "Kegiatan", "Bukti"])
    sheet.append([8.0, "Verifikasi BMD", '=HYPERLINK("https://contoh.id/bukti", "Drive Bukti")'])
    sheet["C2"].value = '=HYPERLINK("https://contoh.id/bukti", "Drive Bukti")'
    buffer = io.BytesIO()
    book.save(buffer)
    text = sources.sheet_text(buffer.getvalue())
    assert "8 | Verifikasi BMD |" in text and "<https://contoh.id/bukti>" in text


async def test_an_xlsx_source_is_read_as_a_table(web):
    from openpyxl import Workbook

    book = Workbook()
    book.active.append(["Tanggal", "Kegiatan"])
    book.active.append(["10/12/2026", "Rapat"])
    buffer = io.BytesIO()
    book.save(buffer)
    web[EXPORT] = httpx.Response(
        200, content=buffer.getvalue(), headers={"content-type": sources.XLSX}
    )
    assert "10/12/2026 | Rapat" in await sources.fetch(EXPORT, HOSTS)
