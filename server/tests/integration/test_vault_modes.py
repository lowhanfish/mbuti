"""Brankas: cara akses dan mengubah data per akun, serta catatan akses (PLANNING 0.17 butir 3)."""

import uuid
from types import SimpleNamespace

from sqlalchemy import select

from app.models import BrowserRun, Task, VaultAccessLog, VaultAccount, WaMessage, WaRequest
from app.models.base import utcnow
from app.services.browser import accounts, runner
from app.services.llm.generation import Generation
from app.services.manager import chat
from app.services.wa import diskusi, pahami
from tests.integration.tasks import ScriptedLlm, create_task, decide, detail, pending, run
from tests.integration.test_app_work import prepare
from tests.integration.test_manager import task as wants
from tests.integration.test_vault import clock, enable, set_responsible  # noqa: F401
from tests.integration.test_whatsapp import NORM, say, verified

ADMIN = "/api/v1/admin"
APP = SimpleNamespace(url="https://app.contoh.test")


async def _account(world, account_id: str) -> VaultAccount:
    async with world.sessions() as session:
        return await session.get(VaultAccount, uuid.UUID(account_id))


async def test_ask_first_then_the_access_is_logged(
    world, sign_in, database, queued_runs, queued_tasks
):
    agent, account_id = await prepare(world, APP, access="ask")
    owner = await sign_in("a_member")
    await verified(owner, database)
    task_id = await create_task(
        owner, agent, title="Laporan harian", brief="Isi laporan harian.", app_account_id=account_id
    )
    await run(database, task_id, ScriptedLlm())
    run_id = queued_runs.pop(0)

    # Tanya dulu: putaran berhenti sebelum peramban dibuka
    assert await runner._claim(world.sessions, uuid.UUID(run_id)) is None
    # WhatsApp memuat pertanyaan izinnya, bukan kabar "ada hasil"
    async with database() as session:
        code = await session.scalar(select(WaRequest.code))
        sent = await session.scalar(
            select(WaMessage)
            .where(WaMessage.direction == "out", WaMessage.phone == NORM)
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
    assert "Boleh saya akses Aplikasi Tiruan" in sent.body and f"#SETUJU-{code}" in sent.body
    assert "Tugasnya: Isi laporan harian." in sent.body
    assert "#REVISI" not in sent.body and "Ada hasil" not in sent.body, sent.body
    reply = await say(database, f"#LIHAT-{code}")
    assert "permintaan izin" in reply and "Tugasnya:" in reply, reply
    assert "Boleh saya akses" in reply
    task = await detail(owner, task_id)
    [approval] = pending(task)
    assert "Boleh saya akses Aplikasi Tiruan" in approval["question"], approval
    shown = (await owner.get(f"{ADMIN}/kerja-aplikasi/{run_id}")).json()["data"]["pending"]
    assert shown["kind"] == "access"
    logs = await owner.get(f"{ADMIN}/role/{agent}/brankas/{account_id}/akses")
    assert logs.status_code == 200 and logs.json()["data"] == []

    decided = await decide(owner, approval["id"], "approved")
    assert decided.status_code == 200, decided.text
    assert queued_runs == [run_id]
    job = await runner._claim(world.sessions, uuid.UUID(run_id))
    assert job is not None and job.auto_change is False

    [entry] = (await owner.get(f"{ADMIN}/role/{agent}/brankas/{account_id}/akses")).json()["data"]
    assert entry["mode"] == "ask" and entry["task_title"] == "Laporan harian"
    assert entry["approved_by_name"] and entry["requested_by_name"]
    assert (await _account(world, account_id)).last_accessed_at is not None
    # Klaim berikutnya dalam putaran yang sama tidak dicatat dua kali
    async with world.sessions() as session:
        row = await session.get(BrowserRun, uuid.UUID(run_id))
        row.status = "queued"
        await session.commit()
    assert await runner._claim(world.sessions, uuid.UUID(run_id)) is not None
    async with world.sessions() as session:
        assert len((await session.scalars(select(VaultAccessLog))).all()) == 1
    viewer = await sign_in("a_viewer")
    hidden = await viewer.get(f"{ADMIN}/role/{agent}/brankas/{account_id}/akses")
    assert hidden.status_code == 403


async def test_rejecting_access_stops_the_task(world, sign_in, database, queued_runs, queued_tasks):
    agent, account_id = await prepare(world, APP, access="ask")
    owner = await sign_in("a_member")
    task_id = await create_task(
        owner, agent, title="Laporan", brief="Isi laporan.", app_account_id=account_id
    )
    await run(database, task_id, ScriptedLlm())
    run_id = queued_runs.pop(0)
    await runner._claim(world.sessions, uuid.UUID(run_id))
    [approval] = pending(await detail(owner, task_id))
    assert (await decide(owner, approval["id"], "rejected", "Jangan.")).status_code == 200
    task = await detail(owner, task_id)
    assert task["status"] == "failed" and queued_runs == []
    async with world.sessions() as session:
        row = await session.get(BrowserRun, uuid.UUID(run_id))
        assert row.status == "stopped" and accounts.ACCESS_OK not in row.inputs
        assert (await session.scalar(select(VaultAccessLog.id))) is None


async def test_automatic_access_and_changes(world, sign_in, database, queued_runs, queued_tasks):
    agent, account_id = await prepare(world, APP, access="auto", change="auto")
    owner = await sign_in("a_member")
    task_id = await create_task(
        owner, agent, title="Kirim laporan", brief="Kirim laporan.", app_account_id=account_id
    )
    await run(database, task_id, ScriptedLlm())
    job = await runner._claim(world.sessions, uuid.UUID(queued_runs.pop(0)))
    assert job is not None and job.auto_change is True
    async with world.sessions() as session:
        log = await session.scalar(select(VaultAccessLog))
        assert log.mode == "auto" and log.approved_by_member_id is None


async def test_only_the_account_owner_turns_on_automatic(world, sign_in, clock):  # noqa: F811
    agent, account_id = await prepare(world, APP, access="ask")
    url = f"{ADMIN}/role/{agent}/brankas/{account_id}/pilihan"
    member, admin = await sign_in("a_member"), await sign_in("a_admin")
    auto = {"access_mode": "auto", "change_mode": "auto", "code": ""}

    assert (await member.post(url, json=auto)).status_code == 403  # belum dua langkah
    secret, _ = await enable(member, clock)
    wrong = await member.post(url, json=auto)
    assert (wrong.status_code, wrong.json()["code"]) == (422, "two_factor_invalid")
    assert (await admin.post(url, json={**auto, "code": "000000"})).status_code == 403
    done = await member.post(url, json={**auto, "code": clock.code(secret)})
    assert done.status_code == 200, done.text
    item = done.json()["data"]
    assert (item["access_mode"], item["change_mode"]) == ("auto", "auto")

    # Admin boleh mencabut tanpa kode; pemantau tidak
    viewer = await sign_in("a_viewer")
    ask = {"access_mode": "ask", "change_mode": "auto", "code": ""}
    assert (await viewer.post(url, json=ask)).status_code == 403
    revoked = await admin.post(url, json=ask)
    assert revoked.status_code == 200 and revoked.json()["data"]["access_mode"] == "ask"

    # Penanggung jawab berganti: pilihan otomatis kembali ke tanya dulu saat dikonfirmasi
    owner = await sign_in("a_owner")
    await set_responsible(world, agent, "a_owner")
    owner_secret, _ = await enable(owner, clock)
    confirmed = await owner.post(
        f"{ADMIN}/role/{agent}/brankas/{account_id}/konfirmasi",
        json={"code": clock.code(owner_secret)},
    )
    assert confirmed.status_code == 200, confirmed.text
    assert (confirmed.json()["data"]["access_mode"], confirmed.json()["data"]["change_mode"]) == (
        "ask",
        "ask",
    )


class ChatLlm:
    """Pembaca maksud menganggapnya revisi; role mengembalikan jawaban dan perubahannya."""

    name = "gemini"

    def __init__(self, change: str):
        self.change = change
        self.permit = False
        self.intent = "revise"

    async def generate(self, model, system, user, schema, **_):
        if "answer" in schema["properties"]:
            data = {"answer": "Baik.", "needed": "", "change": self.change, "permit": self.permit}
        else:
            data = {"intent": self.intent, "code": "", "note": "pakai tanggal 7", "command": ""}
            data["confidence"] = 0.95
        return Generation(data, 10, 5)


async def test_access_request_can_be_discussed_and_changed(
    world, sign_in, database, queued_runs, queued_tasks, monkeypatch
):
    agent, account_id = await prepare(world, APP, access="ask")
    owner = await sign_in("a_member")
    await verified(owner, database)
    task_id = await create_task(
        owner, agent, title="Laporan harian", brief="Isi laporan harian.", app_account_id=account_id
    )
    await run(database, task_id, ScriptedLlm())
    run_id = queued_runs.pop(0)
    assert await runner._claim(world.sessions, uuid.UUID(run_id)) is None

    llm = ChatLlm("Isi untuk tanggal 7 Desember 2026.")
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)
    reply = await say(database, "Bisakah untuk tanggal 7 dulu?")
    assert 'Perubahan dicatat: "Isi untuk tanggal 7 Desember 2026."' in reply, reply
    async with database() as session:
        row = await session.get(BrowserRun, uuid.UUID(run_id))
        assert row.status == "waiting_approval"
        assert "tanggal 7 Desember 2026" in row.inputs["perintah"]
    task = await detail(owner, task_id)
    assert "tanggal 7 Desember 2026" in task["brief"] and len(pending(task)) == 1

    # Pertanyaan biasa dijawab tanpa mengubah tugas
    llm.change = ""
    reply = await say(database, "ini untuk apa?")
    assert reply.startswith("*Rani:* Baik.") and "Perubahan dicatat" not in reply, reply
    assert len(pending(await detail(owner, task_id))) == 1

    # Model yang mengira pertanyaan sebagai izin tidak cukup: kalimatnya harus mengizinkan
    llm.permit = True
    await say(database, "kalau masuk nanti lihat apa?")
    assert len(pending(await detail(owner, task_id))) == 1

    # Pembaca maksud boleh menganggapnya "setuju" biasa; permintaannya tetap tidak hilang
    llm.intent = "approve"
    llm.change = "Hanya lihat rekomendasi lalu laporkan; jangan mengisi atau menyimpan apa pun."
    reply = await say(database, "Iya saya izinkan masuk, lihat rekomendasinya lalu laporkan")
    assert "Izin dicatat" in reply and "Perubahan dicatat" in reply, reply
    assert pending(await detail(owner, task_id)) == [] and queued_runs == [run_id]
    async with database() as session:
        row = await session.get(BrowserRun, uuid.UUID(run_id))
        assert "jangan mengisi" in row.inputs["perintah"]


class FollowLlm:
    """Pembaca maksud menganggapnya permintaan baru; role meneruskannya ke manajer."""

    name = "gemini"

    async def generate(self, model, system, user, schema, **_):
        if "task_brief" in schema["properties"]:
            assert "Pekerjaan yang dibicarakan" in user and "Laporan harian" in user
            data = {
                "answer": "Siap, rangkumannya di bawah.",
                "task_title": "Isi laporan harian dengan tambahan",
                "task_brief": "Isi laporan harian, tambahkan: verifikasi berkas perencanaan.",
            }
        else:
            data = {"intent": "request", "code": "", "note": "", "confidence": 0.9}
        return Generation(data, 10, 5)


async def test_a_follow_up_after_the_task_ends_becomes_a_new_task_to_confirm(
    world, sign_in, database, queued_runs, queued_tasks, monkeypatch
):
    agent, account_id = await prepare(world, APP, access="ask")
    owner = await sign_in("a_member")
    await verified(owner, database)
    task_id = await create_task(
        owner, agent, title="Laporan harian", brief="Isi laporan harian.", app_account_id=account_id
    )
    await run(database, task_id, ScriptedLlm())
    assert await runner._claim(world.sessions, uuid.UUID(queued_runs.pop(0))) is None
    await say(database, "tolak")
    async with database() as session:
        task = await session.get(Task, uuid.UUID(task_id))
        task.status = "completed"
        request = await session.scalar(select(WaRequest))
        request.status, request.decided_at = "decided", utcnow()
        await session.commit()

    llm = FollowLlm()
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)
    manager = ScriptedLlm(wants(title="Isi laporan harian dengan tambahan"))
    monkeypatch.setattr(chat, "get_llm_provider", lambda: manager)
    reply = await say(database, "bisakah kau tambahkan verifikasi berkas perencanaan")
    assert "Tidak ada pekerjaan yang menunggu" not in reply
    assert "Siap, rangkumannya di bawah." in reply and "Dikerjakan: Rani" in reply, reply
    assert "Balas *ya* untuk memulai" in reply
    reply = await say(database, "ya")
    assert reply.startswith("Tugas dibuat untuk Rani"), reply


async def test_an_addition_while_the_role_works_reaches_the_job(
    world, sign_in, database, queued_runs, queued_tasks, monkeypatch
):
    agent, account_id = await prepare(world, APP, access="ask")
    owner = await sign_in("a_member")
    await verified(owner, database)
    task_id = await create_task(
        owner, agent, title="Laporan harian", brief="Isi laporan harian.", app_account_id=account_id
    )
    await run(database, task_id, ScriptedLlm())
    run_id = queued_runs.pop(0)
    assert await runner._claim(world.sessions, uuid.UUID(run_id)) is None
    async with database() as session:
        code = await session.scalar(select(WaRequest.code))
    assert "Dicatat" in await say(database, f"#SETUJU-{code}")

    llm = ChatLlm("Semua kegiatan untuk tanggal 7 Desember 2026.")
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)
    reply = await say(database, "untuk tanggal 7 ya semuanya")
    assert "Diteruskan ke pekerjaan yang sedang berjalan" in reply, reply
    async with database() as session:
        row = await session.get(BrowserRun, uuid.UUID(run_id))
        assert "tanggal 7 Desember 2026" in row.inputs["perintah"]
