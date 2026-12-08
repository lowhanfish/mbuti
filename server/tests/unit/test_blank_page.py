from types import SimpleNamespace

from app.services.browser import session

EMPTY = {"elements": [], "text": ""}
READY = {"elements": [{"ref": 1}], "text": "Penilaian"}


async def test_a_blank_page_is_waited_for(monkeypatch):
    async def no_sleep(_):
        return None

    monkeypatch.setattr(session.asyncio, "sleep", no_sleep)
    pages = [EMPTY, EMPTY, READY]

    async def read():
        return pages.pop(0)

    fake = SimpleNamespace(_read_page=read)
    assert await session.Session.observe(fake) == READY and not pages
