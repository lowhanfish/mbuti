"""Sambungan yang putus ke model diperlakukan sebagai model tidak tersedia."""

import asyncio

import httpx
import httpx2
import pytest

from app.services.llm import generation


class _Pool:
    def __init__(self, error):
        self.error = error

    async def run(self, *_):
        raise self.error


@pytest.mark.parametrize("error", [httpx.ReadError("putus"), httpx2.ReadError("putus")])
def test_a_dropped_connection_lets_the_fallback_model_try(error):
    provider = next(
        value
        for value in vars(generation).values()
        if isinstance(value, type)
        and value.__name__.startswith("Gemini")
        and hasattr(value, "search")
    )()
    provider._pool = _Pool(error)
    with pytest.raises(generation.ModelUnavailable):
        asyncio.run(provider.generate("m", "s", "u", {"type": "OBJECT"}))
