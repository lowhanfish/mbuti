"""
Model lokal lewat sambungan gaya OpenAI (`/v1/chat/completions` dan `/v1/embeddings`).

Cocok untuk Ollama (bawaan, praktis di satu komputer), llama.cpp `llama-server`, dan vLLM: semuanya
menyediakan sambungan yang sama. Tidak ada data yang keluar dari komputer atau server sendiri. Yang
diganti dari bagian yang memakai Gemini:

- menulis jawaban: `LocalLlm` (gambar halaman ikut dikirim bila `LOCAL_LLM_VISION`; Qwen3.5
  multimodal);
- embedding dokumen: `LocalEmbedding` (model embedding open source; dimensi disesuaikan
  dengan skema);
- pembacaan halaman bergambar untuk embedding: model multimodal yang sama menyalin teksnya
  lebih dulu;
- pencarian internet: dimatikan pada profil lokal (data tidak boleh keluar).
"""

import base64
import json
import math
import re
from collections.abc import Sequence

import httpx

from app.core.config import settings
from app.services.llm.generation import (
    Generation,
    ModelFailed,
    ModelUnavailable,
    WebResult,
    lowercase_types,
)

THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


def _base(url: str) -> str:
    return url.rstrip("/")


def _headers() -> dict[str, str]:
    key = settings.LOCAL_LLM_API_KEY.get_secret_value()
    return {"Authorization": f"Bearer {key}"} if key else {}


def read_json_object(text: str) -> dict:
    """Jawaban model lokal kadang dibungkus teks atau blok pikir; ambil objek JSON-nya saja."""
    text = THINK.sub("", text).strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    try:
        data = json.loads(text)
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise
        data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("bukan objek")
    return data


class LocalLlm:
    name = "local"

    def __init__(self, client: httpx.AsyncClient | None = None):
        self._client = client

    async def _post(self, path: str, payload: dict) -> httpx.Response:
        client = self._client or httpx.AsyncClient(timeout=settings.LOCAL_LLM_TIMEOUT_SECONDS)
        try:
            return await client.post(
                f"{_base(settings.LOCAL_LLM_BASE_URL)}{path}", json=payload, headers=_headers()
            )
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise ModelUnavailable(
                f"Server model lokal tidak menjawab: {type(exc).__name__}"
            ) from exc
        finally:
            if self._client is None:
                await client.aclose()

    async def search(self, model: str, query: str) -> WebResult:
        raise ModelUnavailable("Pencarian internet dimatikan pada profil model lokal.")

    async def generate(
        self,
        model: str,
        system: str,
        user: str,
        schema: dict,
        images: Sequence[tuple[str, bytes]] = (),
    ) -> Generation:
        if images and not settings.LOCAL_LLM_VISION:
            raise ModelFailed("Model lokal ini tidak membaca gambar (LOCAL_LLM_VISION=false).")
        instruction = (
            f"{system}\n\nJawab HANYA dengan satu objek JSON yang sesuai skema berikut, "
            "tanpa teks lain:\n"
            f"{json.dumps(lowercase_types(schema), ensure_ascii=False)}"
        )
        content: object = user
        if images:
            parts: list[dict] = [{"type": "text", "text": user}]
            for label, data in images:
                parts.append({"type": "text", "text": f"Gambar {label}:"})
                encoded = base64.b64encode(data).decode()
                parts.append(
                    {"type": "image_url", "image_url": {"url": f"data:image/webp;base64,{encoded}"}}
                )
            content = parts
        payload: dict = {
            # Nama model dari katalog Gemini diabaikan; server lokal hanya punya model yang dimuat
            "model": settings.LOCAL_LLM_MODEL,
            "messages": [
                {"role": "system", "content": instruction},
                {"role": "user", "content": content},
            ],
            "temperature": 0.2,
            "max_tokens": settings.LOCAL_LLM_MAX_TOKENS,
            "stream": False,
        }
        if settings.LOCAL_LLM_REASONING_EFFORT:
            payload["reasoning_effort"] = settings.LOCAL_LLM_REASONING_EFFORT
        response = await self._post(
            "/chat/completions",
            {
                **payload,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "hasil", "schema": lowercase_types(schema)},
                },
            },
        )
        if response.status_code == 400:
            # Sebagian server menolak skema; ulangi dengan JSON bebas yang dijaga petunjuk di atas
            response = await self._post(
                "/chat/completions", {**payload, "response_format": {"type": "json_object"}}
            )
        if response.status_code >= 500:
            raise ModelUnavailable(f"Server model lokal bermasalah ({response.status_code}).")
        if response.status_code >= 400:
            raise ModelFailed(f"Server model lokal menolak permintaan ({response.status_code}).")
        body = response.json()
        usage = body.get("usage") or {}
        input_tokens = int(usage.get("prompt_tokens") or 0)
        output_tokens = int(usage.get("completion_tokens") or 0)
        try:
            message = body["choices"][0]["message"]
            data = read_json_object(message.get("content") or "")
        except (KeyError, IndexError, ValueError, TypeError):
            raise ModelFailed(
                "Jawaban model tidak bisa dibaca.", input_tokens, output_tokens
            ) from None
        return Generation(data, input_tokens, output_tokens)


class LocalEmbedding:
    """Embedding dari server lokal; dipotong ke `EMBEDDING_DIMENSION` bila modelnya lebih lebar."""

    def __init__(self, client: httpx.AsyncClient | None = None, llm: LocalLlm | None = None):
        self._client = client
        self._llm = llm or LocalLlm(client)

    async def _embed(self, text: str) -> list[float]:
        base = settings.LOCAL_EMBEDDING_BASE_URL or settings.LOCAL_LLM_BASE_URL
        client = self._client or httpx.AsyncClient(timeout=settings.LOCAL_LLM_TIMEOUT_SECONDS)
        try:
            response = await client.post(
                f"{_base(base)}/embeddings",
                json={"model": settings.LOCAL_EMBEDDING_MODEL, "input": text[:8000]},
                headers=_headers(),
            )
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise ModelUnavailable(
                f"Server embedding lokal tidak menjawab: {type(exc).__name__}"
            ) from exc
        finally:
            if self._client is None:
                await client.aclose()
        if response.status_code >= 400:
            raise ModelFailed(
                f"Server embedding lokal menolak permintaan ({response.status_code})."
            )
        vector = [float(v) for v in response.json()["data"][0]["embedding"]]
        size = settings.EMBEDDING_DIMENSION
        if len(vector) < size:
            raise ValueError(
                f"Model embedding {settings.LOCAL_EMBEDDING_MODEL} menghasilkan {len(vector)} "
                "dimensi, "
                f"kurang dari skema ({size})."
            )
        if len(vector) > size:
            # Embedding Matryoshka (mis. Qwen3-Embedding) boleh dipotong lalu dinormalkan ulang
            vector = vector[:size]
        length = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / length for v in vector]

    async def embed_document(self, title: str, text: str) -> list[float]:
        return await self._embed(f"{title or 'tanpa judul'}\n{text}")

    async def embed_query(self, query: str) -> list[float]:
        # Qwen3-Embedding menganjurkan petunjuk tugas pada kueri
        return await self._embed(
            "Instruct: Cari potongan dokumen yang menjawab pertanyaan\nQuery: " + query
        )

    async def embed_image(self, data: bytes, mime_type: str, caption: str) -> list[float]:
        """Halaman bergambar disalin menjadi teks oleh model multimodal, lalu di-embedding."""
        reading = ""
        if settings.LOCAL_LLM_VISION:
            try:
                result = await self._llm.generate(
                    settings.LOCAL_LLM_MODEL,
                    "Salin seluruh teks pada gambar halaman apa adanya, termasuk angka dan tabel.",
                    "Tulis isi halaman ini.",
                    {"type": "object", "properties": {"text": {"type": "string"}}},
                    [("halaman", data)],
                )
                reading = str(result.data.get("text", ""))
            except (ModelFailed, ModelUnavailable):
                reading = ""
        return await self._embed(f"{caption}\n{reading}")
