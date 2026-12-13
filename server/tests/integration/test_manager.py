"""Manajer satu pintu, tahap 1: obrolan bukan tugas, dan tugas dibuat hanya sesudah disetujui."""

from sqlalchemy import select

from app.models import LlmCall, Task
from app.services.manager import chat
from tests.integration.tasks import ScriptedLlm
from tests.integration.test_tasks import set_agent
from tests.integration.world import add_agents

URL = "/api/v1/admin/manajer"


def say(intent, reply="Baik.", confidence=0.9, **values):
    return {"intent": intent, "reply": reply, "confidence": confidence, **values}


def task(role="Rani", title="Caption acara besok"):
    return say("task", role=role, title=title, brief="Buatkan caption acara besok.")


async def send(client, text):
    response = await client.post(f"{URL}/pesan", json={"text": text})
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def count_tasks(database):
    async with database() as session:
        return len((await session.scalars(select(Task.id))).all())


async def test_chat_is_not_a_task_and_approval_creates_one(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    llm = ScriptedLlm(say("chat", "Pagi juga."), task(), say("approve", confidence=0.4), task())
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    messages = await send(member, "pagi")
    assert [m["direction"] for m in messages] == ["in", "out"]
    assert messages[-1]["proposal"] is None

    messages = await send(member, "buatkan caption acara besok")
    first = messages[-1]
    assert first["proposal"]["status"] == "pending"
    assert "Rani | Jabatan Rani" in llm.prompt(1)
    assert await count_tasks(database) == 0

    # Persetujuan yang ragu tidak menjalankan apa pun
    await send(member, "hmm ya mungkin")
    assert await count_tasks(database) == 0

    # Usulan baru menggantikan yang lama
    messages = await send(member, "buatkan caption acara besok")
    second = messages[-1]
    assert [m["proposal"]["status"] for m in messages if m["proposal"]] == ["cancelled", "pending"]

    # Orang lain tidak bisa menyetujui usulan ini
    other = await sign_in("a_owner")
    assert (await other.post(f"{URL}/usulan/{second['id']}/setujui")).status_code == 404

    response = await member.post(f"{URL}/usulan/{second['id']}/setujui")
    assert response.status_code == 200, response.text
    proposals = [m["proposal"] for m in response.json()["data"] if m["proposal"]]
    assert proposals[-1]["status"] == "done" and proposals[-1]["task_id"]
    assert queued_tasks == [proposals[-1]["task_id"]]
    assert (await member.post(f"{URL}/usulan/{second['id']}/setujui")).status_code == 409
    assert await count_tasks(database) == 1
    async with database() as session:
        assert (await session.scalars(select(LlmCall.kind))).all() == ["manager"] * 4


async def test_clear_yes_creates_and_viewer_cannot(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    viewer = await sign_in("a_viewer")
    llm = ScriptedLlm(task(), say("approve"), task(), task(role="Entah"))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    await send(member, "buatkan caption acara besok")
    messages = await send(member, "ya jalankan")
    assert messages[-1]["body"].startswith("Tugas dibuat untuk Rani")
    assert await count_tasks(database) == 1

    messages = await send(viewer, "buatkan caption acara besok")
    assert messages[-1]["proposal"] is None and "Pemantau" in messages[-1]["body"]

    # Role karangan model tidak menjadi usulan
    messages = await send(member, "buatkan sesuatu")
    assert messages[-1]["proposal"] is None


async def test_required_inputs_are_asked_before_a_proposal(
    world, sign_in, database, queued_tasks, monkeypatch
):
    [agent] = await add_agents(world, "a", "Rani")
    spec = [{"key": "tujuan", "label": "Tujuan surat", "type": "text", "required": True}]
    await set_agent(world, agent, input_spec=spec)
    member = await sign_in("a_member")
    filled = {**task(), "inputs": [{"key": "tujuan", "value": "Kepala Bidang"}]}
    llm = ScriptedLlm(task(), filled)
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    messages = await send(member, "buatkan surat")
    assert messages[-1]["proposal"] is None and "Tujuan surat" in messages[-1]["body"]
    assert "isian tujuan: Tujuan surat (wajib)" in llm.prompt(0)

    messages = await send(member, "untuk kepala bidang")
    proposal = messages[-1]
    assert proposal["proposal"]["inputs"][0]["value"] == "Kepala Bidang"
    await member.post(f"{URL}/usulan/{proposal['id']}/setujui")
    async with database() as session:
        assert (await session.scalar(select(Task.inputs))) == {"tujuan": "Kepala Bidang"}
