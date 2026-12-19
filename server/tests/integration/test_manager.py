"""Manajer satu pintu, tahap 1: obrolan bukan tugas, dan tugas dibuat hanya sesudah disetujui."""

import uuid

from sqlalchemy import select

from app.models import Agent, LlmCall, Task
from app.services.manager import chat
from tests.integration.tasks import (
    ScriptedLlm,
    create_task,
    decide,
    detail,
    pending,
    relate,
    review,
    run,
    shape,
    work,
)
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
        # Obrolan sekali; tiga lainnya dibaca ulang model cerdas, dan keduanya tercatat
        assert (await session.scalars(select(LlmCall.kind))).all() == ["manager"] * 7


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


def letter_plan(checker="Tegar", **extra):
    roles = [
        {"name": n, "title": t, "goal": g, "instructions": "Ikuti tata naskah dinas."}
        for n, t, g in (
            ("Rani", "Penyusun Surat", "Menyusun surat dinas yang rapi."),
            ("Tegar", "Pemeriksa Surat", "Memeriksa surat sebelum dipakai."),
        )
    ]
    steps = [{"role": "Rani", "action": "work"}, {"role": checker, "action": "review"}]
    plan = {"name": "Surat undangan", "final_approval": True, "new_roles": roles, "steps": steps}
    return say("task", title="Surat undangan rapat", brief="Undangan rapat.", plan=plan, **extra)


async def test_from_empty_to_reviewed_and_approved_letter(
    world, sign_in, database, queued_tasks, monkeypatch
):
    owner = await sign_in("a_owner")
    same = letter_plan(checker="Rani")
    llm = ScriptedLlm(
        letter_plan(), say("task", title="Undangan kedua", flow="Surat undangan"), same
    )
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    messages = await send(owner, "buatkan surat undangan")
    proposal = messages[-1]["proposal"]
    assert [r["name"] for r in proposal["new_roles"]] == ["Rani", "Tegar"]
    async with database() as session:
        assert (await session.scalar(select(Agent.id))) is None

    response = await owner.post(f"{URL}/usulan/{messages[-1]['id']}/setujui")
    task_id = [m for m in response.json()["data"] if m["proposal"]][-1]["proposal"]["task_id"]
    assert task_id, response.text

    await run(database, task_id, ScriptedLlm(work("Draf."), review("approved")))
    result = await detail(owner, task_id)
    assert shape(result) == [("Rani", "work", "done"), ("Tegar", "review", "done")]
    [waiting] = pending(result)
    assert (await decide(owner, waiting["id"], "approved")).status_code == 200
    assert (await detail(owner, task_id))["status"] == "completed"

    # Alurnya tersimpan dan dipakai lagi tanpa membuat role; relasinya tidak tampil di peta
    graph = (await owner.get("/api/v1/admin/relasi/graph")).json()["data"]
    assert graph["relations"] == []
    messages = await send(owner, "satu lagi")
    assert messages[-1]["proposal"]["flow_name"] == "Surat undangan"
    assert "Surat undangan: " in llm.prompt(1) and "Tegar (memeriksa)" in llm.prompt(1)

    # Pembuat tidak boleh memeriksa hasilnya sendiri
    messages = await send(owner, "buat alur lain")
    assert messages[-1]["proposal"] is None

    # Tugas biasa untuk role yang sama tidak ikut diperiksa
    async with database() as session:
        rani = await session.scalar(select(Agent.id).where(Agent.name == "Rani"))
    plain = await create_task(owner, str(rani))
    await run(database, plain, ScriptedLlm(work("Catatan.")))
    assert shape(await detail(owner, plain)) == [("Rani", "work", "done")]


async def test_member_cannot_create_roles(world, sign_in, database, monkeypatch):
    member = await sign_in("a_member")
    monkeypatch.setattr(chat, "get_llm_provider", lambda: ScriptedLlm(letter_plan()))
    messages = await send(member, "buatkan surat")
    assert messages[-1]["proposal"] is None and "pemilik atau admin" in messages[-1]["body"]


async def test_model_without_title_still_gives_a_proposal(world, sign_in, database, monkeypatch):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    llm = ScriptedLlm(say("task", "Baik, saya buatkan.", role="Rani"))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    messages = await send(member, "buatkan caption acara besok")
    proposal = messages[-1]["proposal"]
    assert proposal["status"] == "pending"
    assert proposal["title"] == proposal["brief"] == "buatkan caption acara besok"
    assert await count_tasks(database) == 0


async def test_finished_task_is_reported_in_the_conversation(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    llm = ScriptedLlm(task())
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)
    messages = await send(member, "buatkan caption acara besok")
    response = await member.post(f"{URL}/usulan/{messages[-1]['id']}/setujui")
    assert response.status_code == 200, response.text

    async with database() as session:
        row = await session.scalar(select(Task))
        row.status = "completed"
        await session.commit()

    last = (await member.get(f"{URL}/pesan")).json()["data"][-1]
    assert last["body"].startswith("Tugas selesai: Caption acara besok.")
    assert last["link"] == f"/admin/tugas/{queued_tasks[0]}"


async def test_conversation_is_loaded_in_parts(world, sign_in, monkeypatch):
    member = await sign_in("a_member")
    llm = ScriptedLlm(say("chat", "Satu."), say("chat", "Dua."))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)
    await send(member, "pertama")
    await send(member, "kedua")

    newest = (await member.get(f"{URL}/pesan?limit=2")).json()
    assert [m["body"] for m in newest["data"]] == ["kedua", "Dua."]
    assert newest["has_more"] is True
    everything = (await member.get(f"{URL}/pesan?limit=4")).json()
    assert len(everything["data"]) == 4 and everything["has_more"] is False


async def test_no_proposal_never_sounds_like_one(world, sign_in, database, monkeypatch):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    llm = ScriptedLlm(say("task", "Baik, saya buatkan.", title="Caption harian", role=""))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    last = (await send(member, "buatkan caption harian"))[-1]
    assert last["proposal"] is None
    assert last["body"].startswith("Belum ada yang saya usulkan")


async def test_brief_keeps_the_request_after_a_choice(world, sign_in, database, monkeypatch):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    options = [{"label": "Diperiksa dulu"}, {"label": "Langsung jadi"}]
    llm = ScriptedLlm(say("options", options=options), say("task", role="Rani"))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    await send(member, "buatkan caption acara besok tanpa diperiksa")
    proposal = (await send(member, "2"))[-1]["proposal"]
    assert proposal["brief"] == (
        "buatkan caption acara besok tanpa diperiksa\nPilihan saya: Langsung jadi"
    )


async def test_merging_two_roles_moves_what_they_own(world, sign_in, database, monkeypatch):
    rani, tegar = await add_agents(world, "a", "Rani", "Tegar")
    await set_agent(world, rani, instructions="Susun.")
    await set_agent(world, tegar, instructions="Cetak rangkap dua.")
    owner = await sign_in("a_owner")
    asked = say("merge", role="Tegar", into="Rani")
    llm = ScriptedLlm(asked)
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    messages = await send(owner, "gabungkan Tegar ke Rani")
    proposal = messages[-1]
    assert proposal["proposal"]["kind"] == "merge", proposal
    # Bukan urusan ringan: dibaca ulang oleh model cerdas
    assert len(llm.repeats) == 1 and llm.repeats[0] != llm.calls[0][0]

    response = await owner.post(f"{URL}/usulan/{proposal['id']}/setujui")
    assert response.status_code == 200, response.text
    async with database() as session:
        kept = await session.get(Agent, uuid.UUID(rani))
        gone = await session.get(Agent, uuid.UUID(tegar))
    assert gone.deleted_at is not None and kept.deleted_at is None
    assert "Cetak rangkap dua." in kept.instructions


async def test_maker_and_checker_are_never_merged(world, sign_in, database, monkeypatch):
    rani, tegar = await add_agents(world, "a", "Rani", "Tegar")
    await relate(world, rani, "review", tegar)
    owner = await sign_in("a_owner")
    llm = ScriptedLlm(say("merge", role="Tegar", into="Rani"))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    messages = await send(owner, "gabungkan Tegar ke Rani")
    assert messages[-1]["proposal"] is None and "saling memeriksa" in messages[-1]["body"]


async def test_small_talk_stays_on_the_light_model(world, sign_in, monkeypatch):
    member = await sign_in("a_member")
    llm = ScriptedLlm(say("chat", "Halo juga."))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)

    await send(member, "halo")
    assert len(llm.calls) == 1 and llm.repeats == []

