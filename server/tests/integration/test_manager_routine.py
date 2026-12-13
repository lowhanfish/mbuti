"""Manajer tahap 3: tugas rutin lewat percakapan, izin sekali, dan pilihan di luar cara kerja."""

from sqlalchemy import select

from app.models import AuditLog, BrowserRun, Schedule, ScheduleRun, Task, WaMessage
from app.services.manager import chat
from app.services.schedule import parsing
from app.services.wa import kabar
from tests.integration.tasks import ScriptedLlm, run
from tests.integration.test_app_work import app, prepare  # noqa: F401
from tests.integration.test_manager import URL, letter_plan, say, send, task
from tests.integration.test_whatsapp import NORM, verified
from tests.integration.test_whatsapp import say as wa
from tests.integration.world import add_agents

DAILY = {"frequency": "daily", "time": "08:00", "time_mode": "fixed", "title": "Caption harian"}
MONDAY = {"frequency": "weekly", "weekdays": [1], "time": "09:00", "title": "Caption harian"}
ROUTINES = "/api/v1/admin/tugas-rutin"


def routine_task(**values):
    return {**task(title="Caption harian"), "schedule": "setiap hari pukul 08.00", **values}


def change(action, **values):
    return say("routine", routine="Caption harian", routine_action=action, **values)


def brains(monkeypatch, manager, *schedules):
    reader = ScriptedLlm(*schedules)
    monkeypatch.setattr(chat, "get_llm_provider", lambda: manager)
    monkeypatch.setattr(parsing, "get_llm_provider", lambda: reader)


async def approve(client, messages, expect=200):
    response = await client.post(f"{URL}/usulan/{messages[-1]['id']}/setujui")
    assert response.status_code == expect, response.text
    return response.json().get("data")


async def schedules(database):
    async with database() as session:
        return list(await session.scalars(select(Schedule)))


async def test_routine_is_created_changed_paused_resumed_and_cancelled(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    owner = await sign_in("a_owner")
    member = await sign_in("a_member")
    viewer = await sign_in("a_viewer")
    manager = ScriptedLlm(
        routine_task(),
        change("change", schedule="setiap Senin pukul 09.00"),
        change("pause"),
        change("resume"),
        change("cancel"),
        change("cancel"),
        routine_task(),
    )
    brains(monkeypatch, manager, DAILY, MONDAY, DAILY)

    messages = await send(owner, "tiap hari jam 8 buatkan caption")
    proposal = messages[-1]["proposal"]
    assert (proposal["kind"], proposal["routine"]["action"]) == ("routine", "create")
    assert proposal["routine"]["rule_text"] == "Setiap hari pukul 08.00, libur dilewati."
    assert len(proposal["routine"]["next"]) == 3
    assert await schedules(database) == []

    messages = await approve(owner, messages)
    assert messages[-1]["body"].startswith("Tugas rutin dibuat untuk Rani")
    [saved] = await schedules(database)
    assert saved.status == "active" and saved.next_run_at

    messages = await send(owner, "ganti jadi Senin jam 9")
    assert "Caption harian | Rani | Setiap hari pukul 08.00" in manager.prompt(1)
    assert messages[-1]["proposal"]["routine"]["action"] == "change"
    [unchanged] = await schedules(database)
    assert unchanged.rule["frequency"] == "daily"
    await approve(owner, messages)
    [saved] = await schedules(database)
    assert (saved.rule["frequency"], saved.rule["time"]) == ("weekly", "09:00")

    await approve(owner, await send(owner, "hentikan dulu"))
    assert (await schedules(database))[0].status == "paused"
    await approve(owner, await send(owner, "lanjutkan lagi"))
    assert (await schedules(database))[0].status == "active"

    # Anggota yang bukan penanggung jawab role tidak mendapat usulan
    messages = await send(member, "batalkan caption harian")
    assert messages[-1]["proposal"] is None and "tidak dapat" in messages[-1]["body"]

    await approve(owner, await send(owner, "batalkan saja"))
    [saved] = await schedules(database)
    assert (saved.status, saved.next_run_at) == ("ended", None)

    messages = await send(viewer, "tiap hari buatkan caption")
    assert messages[-1]["proposal"] is None and "Pemantau" in messages[-1]["body"]

    async with database() as session:
        trail = await session.scalars(select(AuditLog.action).order_by(AuditLog.created_at))
        assert [a for a in trail if a.startswith("rutin")] == ["rutin.ubah"] * 5


async def test_outside_the_sop_the_manager_offers_choices(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    options = [
        {"label": "Tetap diperiksa", "description": "Selesai sedikit lebih lama."},
        {"label": "Draf saja", "description": "Belum boleh dikirim."},
    ]
    manager = ScriptedLlm(say("options", "Itu di luar cara kerja.", options=options), task())
    brains(monkeypatch, manager)

    messages = await send(member, "kirim tanpa diperiksa")
    proposal = messages[-1]["proposal"]
    assert (proposal["kind"], len(proposal["options"])) == ("choice", 2)
    await approve(member, messages, expect=409)

    messages = await send(member, "2")
    assert "Pesan pengguna sekarang:\nkirim tanpa diperiksa\nPilihan saya: Draf saja" in manager.prompt(1)
    assert [m["proposal"]["status"] for m in messages if m["proposal"]] == ["done", "pending"]
    async with database() as session:
        assert (await session.scalar(select(Task.id))) is None


async def test_routine_can_use_a_reviewed_flow(world, sign_in, database, queued_tasks, monkeypatch):
    owner = await sign_in("a_owner")
    plan = {**letter_plan(), "schedule": "setiap hari pukul 08.00"}
    brains(monkeypatch, ScriptedLlm(plan), DAILY)

    messages = await approve(owner, await send(owner, "tiap hari buatkan surat undangan"))
    assert messages[-1]["body"].startswith("Tugas rutin dibuat untuk Rani")
    [saved] = await schedules(database)
    assert saved.flow_id
    response = await owner.post(f"{ROUTINES}/{saved.id}/jalankan")
    assert response.status_code == 200, response.text
    async with database() as session:
        assert (await session.scalar(select(Task.flow_id))) == saved.flow_id


async def test_access_is_granted_once_by_the_account_owner(
    world,
    sign_in,
    database,
    app,  # noqa: F811
    queued_runs,
    queued_tasks,
    monkeypatch,
):
    agent, account = await prepare(world, app, access="ask")
    member = await sign_in("a_member")
    brains(monkeypatch, ScriptedLlm(routine_task()), DAILY)

    messages = await send(member, "tiap hari jam 8 isi aplikasi")
    assert "mengizinkan Rani" in messages[-1]["proposal"]["routine"]["permission"]
    await approve(member, messages)
    [saved] = await schedules(database)
    granted = str(world.members["a_member"].id)
    assert saved.app["access_by"] == granted

    response = await member.post(f"{ROUTINES}/{saved.id}/jalankan")
    assert response.status_code == 200, response.text
    async with database() as session:
        task_id = str(await session.scalar(select(ScheduleRun.task_id)))
    await run(database, task_id, ScriptedLlm())
    async with database() as session:
        browser = await session.scalar(select(BrowserRun))
    assert browser.inputs["izin_akses"] == granted and browser.memory == {"change_granted": True}

    # Arahan berubah: izin lama tidak berlaku lagi
    body = {
        "title": "Caption harian",
        "brief": "Isi yang lain.",
        "entry_agent_id": agent,
        "app_account_id": account,
        "budget_limit": saved.budget_limit,
        "rule": saved.rule,
    }
    owner = await sign_in("a_owner")
    response = await owner.put(f"{ROUTINES}/{saved.id}", json=body)
    assert response.status_code == 200, response.text
    assert "access_by" not in (await schedules(database))[0].app


async def test_routine_over_whatsapp_and_run_news(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    owner = await sign_in("a_owner")
    await verified(owner, database)
    brains(monkeypatch, ScriptedLlm(routine_task(), change("cancel")), DAILY)

    reply = await wa(database, "jadwalkan Rani tiap hari jam 8 buatkan caption")
    assert "Tugas rutin baru: *Caption harian*" in reply and "Jadwal: Setiap hari" in reply, reply
    reply = await wa(database, "ya")
    assert reply.startswith("Tugas rutin dibuat untuk Rani"), reply

    [saved] = await schedules(database)
    await owner.post(f"{ROUTINES}/{saved.id}/jalankan")
    async with database() as session:
        made = await session.scalar(select(Task))
        await kabar.on_task_finished(session, made, "completed", "")
        await session.commit()
        sent = await session.scalar(
            select(WaMessage)
            .where(WaMessage.direction == "out", WaMessage.phone == NORM)
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
    assert "Tugas selesai" in sent.body

    # Menyebut nama role pun tetap diurus manajer
    reply = await wa(database, "batalkan tugas rutin caption Rani")
    assert "Batalkan tugas rutin: *Caption harian*" in reply, reply
    reply = await wa(database, "ya")
    assert "dibatalkan" in reply, reply
    assert (await schedules(database))[0].status == "ended"


async def test_new_clock_is_read_when_the_model_leaves_it_out(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    owner = await sign_in("a_owner")
    brains(
        monkeypatch,
        ScriptedLlm(routine_task(), change("change")),
        DAILY,
        {**DAILY, "time": "10:30"},
    )
    await approve(owner, await send(owner, "tiap hari jam 8 buatkan caption"))

    messages = await send(owner, "saya ingin kamu ubah waktunya ke jam 10:30")
    proposal = messages[-1]["proposal"]
    assert proposal["routine"]["rule"]["time"] == "10:30"
    await approve(owner, messages)
    [saved] = await schedules(database)
    assert saved.rule["time"] == "10:30"
