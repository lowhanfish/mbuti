"""Kanal WhatsApp: tiruan, tidak resmi, dan resmi memenuhi antarmuka yang sama."""

import hashlib
import hmac
import json

import httpx
import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.services.wa.channel import (
    ChannelError,
    CloudChannel,
    GatewayChannel,
    MockChannel,
    get_channel,
)


async def test_mock_channel_sends_nothing_and_trusts_no_webhook():
    channel = MockChannel()
    assert (await channel.send("6281", "halo")).startswith("mock-")
    assert channel.authentic(b"{}", {"X-Gateway-Secret": "apa-saja"}) is False
    [msg] = channel.parse({"messages": [{"from": "0812-3456-7890", "text": "ok", "id": "m1"}]})
    assert (msg.phone, msg.text, msg.provider_ref) == ("6281234567890", "ok", "m1")


async def test_gateway_channel_round_trip(monkeypatch):
    monkeypatch.setattr(settings, "WA_GATEWAY_SECRET", SecretStr("rahasia-bersama"))
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["secret"] = request.headers["x-gateway-secret"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "BAE5-1"})

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    assert await channel.send("6281234567890", "teks") == "BAE5-1"
    assert seen == {
        "secret": "rahasia-bersama",
        "body": {"to": "6281234567890", "text": "teks"},
    }
    assert channel.authentic(b"", {"X-Gateway-Secret": "rahasia-bersama"})
    assert not channel.authentic(b"", {"X-Gateway-Secret": "salah"})
    assert not channel.authentic(b"", {})
    [msg] = channel.parse(
        {"from": "6281234567890@s.whatsapp.net", "text": "#SETUJU-K001", "id": "X", "replyTo": "R"}
    )
    assert (msg.phone, msg.reply_to_ref) == ("6281234567890", "R")


async def test_gateway_without_secret_trusts_nothing(monkeypatch):
    monkeypatch.setattr(settings, "WA_GATEWAY_SECRET", SecretStr(""))
    assert not GatewayChannel().authentic(b"", {"X-Gateway-Secret": ""})


async def test_gateway_failure_is_retryable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(502)

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    with pytest.raises(ChannelError):
        await channel.send("6281234567890", "teks")


async def test_cloud_channel_signature_parse_and_send(monkeypatch):
    monkeypatch.setattr(settings, "WA_CLOUD_APP_SECRET", SecretStr("app-secret"))
    monkeypatch.setattr(settings, "WA_CLOUD_PHONE_NUMBER_ID", "1234")
    monkeypatch.setattr(settings, "WA_CLOUD_TOKEN", SecretStr("token-rahasia"))
    sent = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent["url"] = str(request.url)
        sent["auth"] = request.headers["authorization"]
        sent["body"] = json.loads(request.content)
        return httpx.Response(200, json={"messages": [{"id": "wamid.ABC"}]})

    channel = CloudChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    assert await channel.send("6281234567890", "teks") == "wamid.ABC"
    assert sent["url"].endswith("/1234/messages") and sent["auth"] == "Bearer token-rahasia"
    assert sent["body"]["to"] == "6281234567890" and sent["body"]["text"]["body"] == "teks"

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "6281234567890",
                                    "id": "wamid.IN",
                                    "text": {"body": "oke setuju"},
                                    "context": {"id": "wamid.ABC"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    body = json.dumps(payload).encode()
    good = "sha256=" + hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
    assert channel.authentic(body, {"X-Hub-Signature-256": good})
    assert not channel.authentic(body + b" ", {"X-Hub-Signature-256": good})
    assert not channel.authentic(body, {})
    [msg] = channel.parse(payload)
    assert (msg.text, msg.reply_to_ref) == ("oke setuju", "wamid.ABC")


async def test_cloud_without_configuration_refuses_to_send(monkeypatch):
    monkeypatch.setattr(settings, "WA_CLOUD_PHONE_NUMBER_ID", "")
    with pytest.raises(ChannelError):
        await CloudChannel().send("6281234567890", "teks")


def test_channel_is_chosen_by_configuration(monkeypatch):
    get_channel.cache_clear()
    for name in ("mock", "unofficial", "official"):
        monkeypatch.setattr(settings, "WA_CHANNEL", name)
        get_channel.cache_clear()
        assert get_channel().name == name
    get_channel.cache_clear()


async def test_gateway_status_for_admin_page(monkeypatch):
    from app.api.v1.endpoints.admin.whatsapp.service import gateway_status
    from app.core.exceptions import UnprocessableEntityException

    monkeypatch.setattr(settings, "WA_GATEWAY_SECRET", SecretStr("rahasia-bersama"))
    replies = iter(
        [
            httpx.Response(200, json={"connected": False, "qr": None, "phone": None}),
            httpx.Response(200, json={"connected": False, "qr": "2@abc,def", "phone": None}),
            httpx.Response(200, json={"connected": True, "qr": None, "phone": "6281234567890"}),
            httpx.Response(403, json={"error": "ditolak"}),
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/status"
        assert request.headers["x-gateway-secret"] == "rahasia-bersama"
        return next(replies)

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(settings, "WA_CHANNEL", "unofficial")
    assert (await gateway_status(channel)).state == "starting"
    waiting = await gateway_status(channel)
    assert waiting.state == "waiting" and waiting.qr_svg.startswith("data:image/svg+xml")
    linked = await gateway_status(channel)
    assert (linked.state, linked.phone, linked.qr_svg) == ("connected", "6281234567890", None)
    assert (await gateway_status(channel)).state == "offline"

    monkeypatch.setattr(settings, "WA_CHANNEL", "mock")
    with pytest.raises(UnprocessableEntityException):
        await gateway_status(channel)


async def test_gateway_sends_a_file(monkeypatch):
    monkeypatch.setattr(settings, "WA_GATEWAY_SECRET", SecretStr("rahasia-bersama"))
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "BAE5-2"})

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    ref = await channel.send_file(
        "6281234567890", b"%PDF-1", "Surat.pdf", "application/pdf", "K003"
    )
    assert ref == "BAE5-2" and seen["path"] == "/kirim-berkas"
    assert seen["body"]["data"] == "JVBERi0x" and seen["body"]["fileName"] == "Surat.pdf"
    assert CloudChannel.files is False


async def test_gateway_typing_marks_the_message_and_never_blocks_the_reply(monkeypatch):
    monkeypatch.setattr(settings, "WA_GATEWAY_SECRET", SecretStr("rahasia-bersama"))
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"], seen["body"] = request.url.path, json.loads(request.content)
        return httpx.Response(200, json={"ok": True})

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    await channel.typing("6281234567890", "MSG-1")
    assert seen == {"path": "/mengetik", "body": {"to": "6281234567890", "id": "MSG-1"}}

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("mati")

    # Layanan mati: tidak ada galat, balasan tetap disusun
    await GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(down))).typing(
        "6281234567890", None
    )
