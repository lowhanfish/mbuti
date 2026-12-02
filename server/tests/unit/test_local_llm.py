"""Penyedia model lokal: sambungan gaya OpenAI, embedding yang dipotong, dan yang dimatikan."""

import json

import httpx
import pytest

from app.core.config import settings
from app.services.engine.web import should_search
from app.services.llm.catalog import active_catalog, cost_in_rupiah
from app.services.llm.generation import ModelFailed, ModelUnavailable
from app.services.llm.local import LocalEmbedding, LocalLlm, read_json_object

SCHEMA = {"type": "object", "properties": {"status": {"type": "string"}}}


def client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def chat(content: str, prompt=11, completion=7) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
        },
    )


def test_json_is_read_from_noisy_answers():
    assert read_json_object('{"a": 1}') == {"a": 1}
    assert read_json_object('<think>mikir dulu {x}</think>\n```json\n{"a": 2}\n```') == {"a": 2}
    assert read_json_object('Berikut hasilnya: {"a": 3} semoga membantu') == {"a": 3}
    with pytest.raises(ValueError):
        read_json_object("tidak ada objek")


async def test_generate_sends_schema_and_local_model_name(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content), url=str(request.url))
        return chat('{"status": "done"}')

    result = await LocalLlm(client(handler)).generate(
        "gemini-3.5-flash-lite", "Aturan.", "Soal.", SCHEMA
    )
    assert result.data == {"status": "done"} and (result.input_tokens, result.output_tokens) == (
        11,
        7,
    )
    assert seen["url"].endswith("/v1/chat/completions")
    # Nama model Gemini dari katalog tidak dikirim ke server lokal
    assert seen["model"] == settings.LOCAL_LLM_MODEL
    assert seen["response_format"]["json_schema"]["schema"] == SCHEMA
    assert "tanpa teks lain" in seen["messages"][0]["content"]


async def test_schema_rejected_falls_back_to_json_object():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body["response_format"]["type"])
        if body["response_format"]["type"] == "json_schema":
            return httpx.Response(400, json={"error": "tidak didukung"})
        return chat('{"status": "ok"}')

    result = await LocalLlm(client(handler)).generate("m", "s", "u", SCHEMA)
    assert calls == ["json_schema", "json_object"] and result.data["status"] == "ok"


async def test_images_go_as_data_uris_or_are_refused(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return chat("{}")

    llm = LocalLlm(client(handler))
    await llm.generate("m", "s", "u", SCHEMA, [("A1", b"gambar")])
    parts = seen["messages"][1]["content"]
    assert parts[0]["type"] == "text" and parts[-1]["image_url"]["url"].startswith(
        "data:image/webp;base64,"
    )

    monkeypatch.setattr(settings, "LOCAL_LLM_VISION", False)
    with pytest.raises(ModelFailed):
        await llm.generate("m", "s", "u", SCHEMA, [("A1", b"gambar")])


async def test_server_problems_are_classified():
    unreachable = LocalLlm(client(lambda r: (_ for _ in ()).throw(httpx.ConnectError("mati"))))
    with pytest.raises(ModelUnavailable):
        await unreachable.generate("m", "s", "u", SCHEMA)
    broken = LocalLlm(client(lambda r: httpx.Response(503)))
    with pytest.raises(ModelUnavailable):
        await broken.generate("m", "s", "u", SCHEMA)
    refused = LocalLlm(client(lambda r: httpx.Response(401)))
    with pytest.raises(ModelFailed):
        await refused.generate("m", "s", "u", SCHEMA)
    unreadable = LocalLlm(client(lambda r: chat("bukan json")))
    with pytest.raises(ModelFailed):
        await unreadable.generate("m", "s", "u", SCHEMA)


async def test_web_search_is_off_for_the_local_profile(monkeypatch):
    with pytest.raises(ModelUnavailable):
        await LocalLlm().search("m", "harga terbaru")
    assert should_search(True, "role", "harga terbaru", []) is True
    monkeypatch.setattr(settings, "LLM_PROVIDER", "local")
    assert should_search(True, "role", "harga terbaru", []) is False


async def test_embedding_is_cut_to_the_schema_dimension_and_normalised():
    wide = [3.0, 4.0] + [0.0] * 1022

    def handler(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content)["model"] == settings.LOCAL_EMBEDDING_MODEL
        return httpx.Response(200, json={"data": [{"embedding": wide}]})

    vector = await LocalEmbedding(client(handler)).embed_document("Judul", "Isi")
    assert len(vector) == settings.EMBEDDING_DIMENSION
    assert abs(sum(v * v for v in vector) - 1.0) < 1e-9 and round(vector[0], 3) == 0.6

    narrow = LocalEmbedding(
        client(lambda r: httpx.Response(200, json={"data": [{"embedding": [0.1] * 100}]}))
    )
    with pytest.raises(ValueError):
        await narrow.embed_query("pertanyaan")


async def test_page_images_are_read_by_the_vision_model_before_embedding(monkeypatch):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append(request.url.path)
        if request.url.path.endswith("/chat/completions"):
            return chat('{"text": "Kuitansi Rp1.100.000"}')
        assert ("Kuitansi Rp1.100.000" in body["input"]) is settings.LOCAL_LLM_VISION
        return httpx.Response(200, json={"data": [{"embedding": [0.5] * 768}]})

    embedding = LocalEmbedding(client(handler))
    assert len(await embedding.embed_image(b"x", "image/webp", "Judul")) == 768
    assert seen[0].endswith("/chat/completions") and seen[1].endswith("/embeddings")

    # Tanpa model multimodal, keterangan halaman saja yang di-embedding
    monkeypatch.setattr(settings, "LOCAL_LLM_VISION", False)
    seen.clear()
    await LocalEmbedding(client(handler)).embed_image(b"x", "image/webp", "Judul")
    assert seen == ["/v1/embeddings"]


def test_local_profile_costs_nothing_and_lists_one_model(monkeypatch):
    assert cost_in_rupiah("gemini-4-neon", 1_000_000, 1_000_000) > 0
    monkeypatch.setattr(settings, "LLM_PROVIDER", "local")
    assert cost_in_rupiah("gemini-4-neon", 1_000_000, 1_000_000) == 0
    assert list(active_catalog()) == [settings.LOCAL_LLM_MODEL]
