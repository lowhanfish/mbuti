"""Catatan database diulang di tempat saat sambungan putus; letak galat dicatat tanpa isinya."""

import pytest
from sqlalchemy.exc import OperationalError

from app.services.browser import live, runner


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(runner, "DB_RETRY_PAUSES", (0, 0))


async def test_a_dropped_connection_is_retried_in_place():
    calls = []

    @runner.retry_db
    async def save():
        calls.append(1)
        if len(calls) < 3:
            raise OperationalError("UPDATE browser_runs SET memory=%(m)s", {"m": "rahasia"}, None)
        return "tersimpan"

    assert await save() == "tersimpan" and len(calls) == 3


async def test_it_gives_up_after_the_last_pause():
    @runner.retry_db
    async def save():
        raise OperationalError("SELECT 1", {}, None)

    with pytest.raises(OperationalError):
        await save()


def test_the_place_names_code_and_sql_but_not_values():
    try:
        raise OperationalError("UPDATE browser_runs SET memory=%(m)s", {"m": "rahasia"}, None)
    except OperationalError as exc:
        place = runner.where(exc)
    assert "test_browser_db_retry" not in place  # hanya kode di app/
    assert "UPDATE browser_runs" in place and "rahasia" not in place


def test_owner_answers_stay_after_the_history_is_cut():
    answer = f'- Anda bertanya: "Tautan bukti?" {live.ANSWERED} "pakai https://contoh.id"'
    source = "- Sumber https://contoh.id/a diambil (baca saja). Isinya: lama"
    newer = "- Sumber https://contoh.id/a diambil (baca saja). Isinya: baru"
    history = [answer, source, newer, *[f"- langkah {n}" for n in range(live.MAX_HISTORY)]]
    kept = live.pinned(history)
    assert answer in kept and newer in kept and source not in kept
    assert live.pinned(history[-live.MAX_HISTORY :]) == []
