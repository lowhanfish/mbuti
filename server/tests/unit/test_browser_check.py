from types import SimpleNamespace

from app.services.browser import live


def work(ask) -> live.Work:
    session = SimpleNamespace(redact=lambda text: text, screenshot=_no_picture)
    return live.Work(
        session, ask, "rencana aksi Desember", "", [], [], {}, live.new_memory(), today="15 Des"
    )


async def _no_picture():
    return None


async def test_check_sees_command_answer_and_page():
    seen = []

    async def ask(system, user, schema, images=None):
        seen.append(user)
        return {"sesuai": False, "alasan": "Periodenya Triwulan I."}

    verdict = await work(ask).verify("Daftar", {"title": "Rencana Aksi", "text": "TRIWULAN I"})

    assert verdict["sesuai"] is False
    assert all(part in seen[0] for part in ("rencana aksi Desember", "TRIWULAN I", "Daftar"))


async def test_check_failure_does_not_lose_the_work():
    async def ask(*_, **__):
        raise RuntimeError("model mati")

    assert await work(ask).verify("Daftar", {"title": "", "text": ""}) == {}
