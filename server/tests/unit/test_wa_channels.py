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
