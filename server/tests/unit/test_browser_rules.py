"""Penggolongan tombol dan pengaman alamat."""

import asyncio

import pytest

from app.core.config import settings
from app.services.browser.network import (
    RequestGate,
    allowed,
    connect_first,
    is_login_request,
    is_public,
    local_targets,
    request_origin,
    resolve,
)
from app.services.browser.risk import click_risk, is_card_field

POST_FORM = {"method": "post", "action_path": "/laporan"}


@pytest.mark.parametrize(
    ("element", "expected"),
    [
        ({"role": "button", "name": "Kirim laporan"}, "submit"),
        ({"role": "button", "name": "Hapus"}, "delete"),
        ({"role": "link", "name": "Hapus data", "href": "/x/1/hapus"}, "delete"),
        ({"role": "button", "name": "Bayar sekarang"}, "payment"),
        ({"role": "link", "name": "Laporan Pembayaran", "href": "/pembayaran"}, "none"),
        ({"role": "link", "name": "Tambah laporan", "href": "/laporan/baru"}, "none"),
        ({"role": "link", "name": "Simpan", "href": "#"}, "submit"),
        (
            {"role": "button", "tag": "button", "type": "", "name": "OK", "form": POST_FORM},
            "submit",
        ),
        (
            {
                "role": "button",
                "tag": "button",
                "type": "submit",
                "name": "Cari",
                "form": {"method": "get"},
            },
            "none",
        ),
        ({"role": "button", "tag": "button", "type": "button", "name": "Buka menu"}, "none"),
        ({"role": "checkbox", "name": "Kirim salinan"}, "none"),
    ],
)
def test_click_risk(element, expected):
    assert click_risk(element) == expected


def test_card_fields_are_recognised():
    assert is_card_field({"autocomplete": "cc-number"})
    assert is_card_field({"name": "Nomor kartu"})
    assert not is_card_field({"name": "Nomor surat", "autocomplete": ""})


@pytest.mark.parametrize(
    ("address", "public"),
    [
        ("8.8.8.8", True),
        ("127.0.0.1", False),
        ("10.1.2.3", False),
        ("192.168.0.10", False),
        ("169.254.169.254", False),
        ("::1", False),
        ("fd00::1", False),
        ("::ffff:10.0.0.1", False),
        ("0.0.0.0", False),
    ],
)
def test_internal_addresses_are_not_public(address, public):
    assert is_public(address) is public


async def test_internal_hosts_only_when_registered_outside_production(monkeypatch):
    origins = frozenset({"http://127.0.0.1:8765"})
    local = local_targets(origins)

    addresses = await resolve("127.0.0.1", 8765)
    assert allowed("127.0.0.1", 8765, addresses, local)
    assert not allowed("127.0.0.1", 5432, addresses, local)
    monkeypatch.setattr(settings, "APP_ENV", "production")
    assert not allowed("127.0.0.1", 8765, addresses, local_targets(origins))


async def test_unknown_host_names_are_not_resolved():
    assert await resolve("tidak-ada.invalid", 443) is None


async def test_proxy_tries_the_next_address_when_one_does_not_answer():
    server = await asyncio.start_server(lambda _, writer: writer.close(), "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    async with server:
        _, writer = await connect_first(["::1", "127.0.0.1"], port)
        assert writer.get_extra_info("peername")[0] == "127.0.0.1"
        writer.close()
    with pytest.raises(OSError):
        await connect_first(["127.0.0.1"], port)


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("ws://localhost:3000/_next/hmr?id=1", True),
        ("ws://localhost:3000/_next/webpack-hmr", True),
        ("ws://localhost:3000/soket", False),
        ("ws://localhost:3999/_next/hmr", False),
        ("wss://app.test/_next/hmr", False),
    ],
)
def test_only_the_local_dev_server_socket_is_opened(url, allowed, monkeypatch):
    gate = RequestGate(frozenset({"http://localhost:3000", "https://app.test"}))
    assert gate.is_dev_socket(url) is allowed
    monkeypatch.setattr(settings, "APP_ENV", "production")
    assert gate.is_dev_socket(url) is False


@pytest.mark.parametrize(
    ("url", "origin"),
    [
        ("https://App.test:443/a?b=1", "https://app.test"),
        ("wss://app.test/soket", "https://app.test"),
        ("data:text/html,x", ""),
        ("file:///etc/passwd", ""),
    ],
)
def test_request_origin(url, origin):
    assert request_origin(url) == origin


@pytest.mark.parametrize(
    ("method", "path", "body", "login"),
    [
        ("POST", "/auth/realms/x/protocol/openid-connect/token", "grant_type=refresh_token", True),
        ("POST", "/oauth/token", "grant_type=authorization_code&code=1", True),
        ("POST", "/oauth2/token", "grant_type=refresh_token", True),
        ("POST", "/oauth/token", "grant_type=client_credentials", False),
        ("POST", "/oauth/token", "grant_type=password&username=a", False),
        ("POST", "/api/token", "grant_type=refresh_token", False),
        ("POST", "/oauth/token/hapus", "grant_type=refresh_token", False),
        ("PUT", "/oauth/token", "grant_type=refresh_token", False),
        # Perpanjangan sesi milik aplikasi (ASN Digital)
        ("PUT", "/api/refresh", '{"refresh_token": "abc"}', True),
        ("POST", "/auth/refresh-token", '{"refreshToken": "abc"}', True),
        ("POST", "/api/token/refresh", "refresh_token=abc", True),
        ("PUT", "/api/refresh", '{"refresh_token": "abc", "nama": "Budi"}', False),
        ("PUT", "/api/refresh", '{"client_id": "portal"}', False),
        ("PUT", "/api/refresh", '{"refresh_token": "abc", "grant_type": "password"}', False),
        ("PUT", "/api/refresh", '{"refresh_token": {"isi": 1}}', False),
        ("PUT", "/api/refresh", "", False),
        ("DELETE", "/api/refresh", '{"refresh_token": "abc"}', False),
        ("PUT", "/api/data/refresh-cache", '{"refresh_token": "abc"}', False),
        ("POST", "/api/pegawai", '{"refresh_token": "abc"}', False),
    ],
)
def test_only_login_requests_pass_as_login(method, path, body, login):
    request = type(
        "Request", (), {"method": method, "url": f"https://sso.contoh.id{path}", "post_data": body}
    )()
    assert is_login_request(request) is login


def test_an_opened_item_is_marked_on_the_page():
    from app.services.browser.live import element_line

    class Plain:
        def redact(self, text):
            return text

    item = {"ref": 4, "role": "button", "name": "S-2 Magister"}
    marked = element_line(Plain(), item, frozenset({"s-2 magister"}))
    assert marked == '[4] button "S-2 Magister" (sudah dibuka)'
    assert element_line(Plain(), item) == '[4] button "S-2 Magister"'


def test_a_covered_element_tells_the_role_to_close_the_window_first():
    from playwright.async_api import Error as PlaywrightError

    from app.services.browser.session import COVERED, Refused, Session

    async def blocked(message):
        raise PlaywrightError(message)

    def refusal(message):
        with pytest.raises(Refused) as caught:
            asyncio.run(Session._act(None, blocked(message)))
        return str(caught.value)

    assert refusal("<div class=modal> intercepts pointer events") == COVERED
    assert refusal("Element is not visible") == "Elemen tidak bisa dipakai."


def test_answer_cells_that_were_not_read_are_flagged():
    from app.services.browser.live import ungrounded

    read = ["Nomor Ijazah\n23 Dd 0002053\nTahun Lulus\n1998"]
    table = "| Jenjang | Nomor Ijazah | Tahun |\n| --- | --- | --- |\n| SD | 23 Dd 0002053 | 1998 |"
    assert ungrounded(table, read) == []
    invented = table + "\n| SMP | 04 SMP 0654321 | 2001 |"
    assert ungrounded(invented, read) == ["04 SMP 0654321"]
