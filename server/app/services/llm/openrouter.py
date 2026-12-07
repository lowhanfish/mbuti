"""
OpenRouter: satu kunci untuk banyak model, termasuk yang gratis. Dipakai ruang kerja role untuk
pekerjaan yang tidak memuat data sensitif; model gratis boleh menyimpan dan melatih dari prompt,
jadi jangan dipakai untuk data pegawai atau dokumen internal.

Bentuknya sama dengan model lokal (sambungan gaya OpenAI), dengan alamat dan kunci OpenRouter.
"""

import base64
import json
from collections.abc import Sequence

import httpx

from app.core.config import settings
from app.services.llm.generation import Generation, ModelFailed, ModelUnavailable, WebResult
from app.services.llm.local import read_json_object

URL = "https://openrouter.ai/api/v1/chat/completions"


def _lowercase_types(value):
    """Skema gaya Gemini memakai STRING/OBJECT; model lain mengenal string/object."""
    if isinstance(value, dict):
        return {
            k: (v.lower() if k == "type" and isinstance(v, str) else _lowercase_types(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_lowercase_types(v) for v in value]
    return value


class OpenRouterLlm:
    name = "openrouter"

    def __init__(self, client: httpx.AsyncClient | None = None):
        self._client = client

    async def search(self, model: str, query: str) -> WebResult:
        raise ModelUnavailable("Pencarian internet tidak tersedia lewat OpenRouter.")

    async def generate(
        self,
        model: str,
        system: str,
        user: str,
        schema: dict,
        images: Sequence[tuple[str, bytes]] = (),
    ) -> Generation:
        key = settings.OPENROUTER_API.get_secret_value()
        if not key:
            raise ModelUnavailable("Kunci OpenRouter belum diisi (OPENROUTER_API).")
        instruction = (
            f"{system}\n\nJawab HANYA dengan satu objek JSON yang sesuai skema berikut, "
            "tanpa teks lain:\n"
            f"{json.dumps(_lowercase_types(schema), ensure_ascii=False)}"
        )
        content: object = user
        if images:
            parts: list[dict] = [{"type": "text", "text": user}]
            for label, data in images:
                encoded = base64.b64encode(data).decode()
                parts.append({"type": "text", "text": f"Gambar {label}:"})
                parts.append(
                    {"type": "image_url", "image_url": {"url": f"data:image/webp;base64,{encoded}"}}
                )
            content = parts
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": instruction},
                {"role": "user", "content": content},
            ],
            "temperature": 0.3,
            "response_format": {"type": "json_object"},
        }
        client = self._client or httpx.AsyncClient(timeout=settings.OPENROUTER_TIMEOUT_SECONDS)
        try:
            response = await client.post(
                URL, json=payload, headers={"Authorization": f"Bearer {key}"}
            )
            if response.status_code == 400:
                # Sebagian model tidak mengenal response_format; petunjuk di atas tetap berlaku
                payload.pop("response_format")
                response = await client.post(
                    URL, json=payload, headers={"Authorization": f"Bearer {key}"}
                )
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise ModelUnavailable(f"OpenRouter tidak menjawab: {type(exc).__name__}") from exc
        finally:
            if self._client is None:
                await client.aclose()
        if response.status_code in (402, 408, 429) or response.status_code >= 500:
            raise ModelUnavailable(
                f"Model {model} sedang tidak bisa dipakai ({response.status_code})."
            )
        if response.status_code >= 400:
            raise ModelFailed(f"OpenRouter menolak permintaan ({response.status_code}).")
        body = response.json()
        usage = body.get("usage") or {}
        input_tokens = int(usage.get("prompt_tokens") or 0)
        output_tokens = int(usage.get("completion_tokens") or 0)
        try:
            text = body["choices"][0]["message"]["content"] or ""
            return Generation(read_json_object(text), input_tokens, output_tokens)
        except (KeyError, IndexError, ValueError, TypeError):
            raise ModelFailed(
                "Jawaban model tidak bisa dibaca.", input_tokens, output_tokens
            ) from None
