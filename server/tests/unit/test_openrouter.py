"""OpenRouter: jawaban dibaca sebagai JSON dan model yang sibuk dilaporkan tidak tersedia."""

import json

import httpx
import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.services.llm.generation import ModelFailed, ModelUnavailable
from app.services.llm.openrouter import OpenRouterLlm

SCHEMA = {"type": "OBJECT", "properties": {"a": {"type": "STRING"}}, "required": ["a"]}


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "OPENROUTER_API", SecretStr("kunci-uji"))


def llm(handler) -> OpenRouterLlm:
    return OpenRouterLlm(httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def reply(text: str, status: int = 200) -> httpx.Response:
    body = {
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 3},
    }
    return httpx.Response(status, json=body)


async def test_json_in_a_fenced_block_is_read_and_tokens_counted():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return reply('```json\n{"a": "halo"}\n```')

    result = await llm(handler).generate("m:free", "Sistem", "Pengguna", SCHEMA)

    assert result.data == {"a": "halo"} and (result.input_tokens, result.output_tokens) == (5, 3)
    assert seen["auth"] == "Bearer kunci-uji"
    # Skema gaya Gemini diubah ke huruf kecil agar model lain mengenalnya
    assert '"type": "object"' in seen["body"]["messages"][0]["content"]


async def test_model_without_response_format_is_retried_without_it():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append("response_format" in body)
        return reply("", 400) if "response_format" in body else reply('{"a": "ok"}')

    result = await llm(handler).generate("m:free", "s", "u", SCHEMA)

    assert result.data == {"a": "ok"} and calls == [True, False]


async def test_busy_model_is_unavailable_and_bad_answer_is_failed():
    with pytest.raises(ModelUnavailable):
        await llm(lambda r: httpx.Response(429)).generate("m:free", "s", "u", SCHEMA)
    with pytest.raises(ModelFailed):
        await llm(lambda r: reply("bukan json sama sekali")).generate("m:free", "s", "u", SCHEMA)


async def test_missing_key_is_reported_without_calling_out(monkeypatch):
    monkeypatch.setattr(settings, "OPENROUTER_API", SecretStr(""))

    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("tidak boleh memanggil tanpa kunci")

    with pytest.raises(ModelUnavailable):
        await llm(handler).generate("m:free", "s", "u", SCHEMA)
