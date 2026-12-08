"""Perintah lewat WhatsApp: tugas, cara kerja, dan sambungan (PLANNING 0.17 butir 1)."""

import uuid

from sqlalchemy import select

from app.models import (
    AuditLog,
    SkillProposal,
    Task,
    ToolRequest,
    VaultAccount,
    WaCommand,
    WaMessage,
)
from app.services.vault import secrets
from app.services.wa import diskusi, kabar, pahami
from tests.integration.tasks import ScriptedLlm
from tests.integration.test_tasks import set_agent
from tests.integration.test_whatsapp import NORM, say, verified
from tests.integration.world import add_agents


def command(action="task", role="Rani", **values) -> dict:
    return {
        "intent": "command",
        "code": "",
        "note": "",
        "confidence": 0.9,
        "action": action,
        "role": role,
        "title": values.get("title", "Caption acara besok"),
        "brief": values.get("brief", "Buatkan caption Instagram untuk acara besok."),
        "app": values.get("app", ""),
    }


async def test_task_is_summarised_then_created_after_yes(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani", "Tegar")
    member = await sign_in("a_member")
    await verified(member, database)
    unclear = {"intent": "unclear", "code": "", "note": "", "confidence": 0.2}
    llm = ScriptedLlm(command(), command(title="Caption acara Senin"), unclear)
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)

    reply = await say(database, "Rani, tolong buatkan caption acara besok")
    assert "*Tugas untuk Rani*" in reply and "Balas *ya*" in reply, reply
    # Model diberi daftar role yang bisa diberi perintah
    assert "Rani, Tegar" in llm.prompt(0)
    async with database() as session:
        assert (await session.scalar(select(Task.id))) is None

    # Perbaikan menggantikan rangkuman sebelumnya
    reply = await say(database, "judulnya acara Senin saja")
    assert "Caption acara Senin" in reply
    reply = await say(database, "ya")
    assert reply.startswith("Tugas dibuat untuk Rani: Caption acara Senin"), reply
    async with database() as session:
        task = await session.scalar(select(Task))
        assert task.created_by_member_id == world.members["a_member"].id
        commands = (await session.scalars(select(WaCommand).order_by(WaCommand.created_at))).all()
        assert [c.status for c in commands] == ["cancelled", "done"]
        assert commands[1].task_id == task.id
        audit = await session.scalar(select(AuditLog).where(AuditLog.action == "tugas.buat"))
        assert "lewat WhatsApp" in audit.target
    assert queued_tasks == [str(task.id)]
    # "ya" berikutnya tidak membuat tugas kedua
    assert not (await say(database, "ya") or "").startswith("Tugas dibuat")

    # Kabar selesai dikirim ke nomor pemberi perintah, hanya dengan tautannya
    async with database() as session:
        task = await session.get(Task, task.id)
        await kabar.on_task_finished(session, task, "completed", "")
        await session.commit()
        sent = await session.scalar(
            select(WaMessage)
            .where(WaMessage.direction == "out", WaMessage.phone == NORM)
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
    assert "Tugas selesai" in sent.body and "kirim hasilnya" not in sent.body


async def test_role_with_one_app_account_works_in_that_app(
    world, sign_in, database, queued_tasks, monkeypatch
):
    """Isian wajib formulir tidak bisa diisi lewat WhatsApp; akun aplikasi tunggal dipakai."""
    [agent] = await add_agents(world, "a", "Rani")
    await set_agent(
        world,
        agent,
        owner_member_id=world.members["a_member"].id,
        input_spec=[{"key": "produk", "label": "Produk", "type": "text", "required": True}],
    )
    async with world.sessions() as session:
        account = VaultAccount(
            id=uuid.uuid4(),
            organization_id=world.organizations["a"].id,
            agent_id=uuid.UUID(agent),
            name="Aplikasi Tiruan",
            responsible_member_id=world.members["a_member"].id,
            password_changed_at=world.members["a_member"].joined_at,
        )
        for column, value in (
            ("url", "http://localhost/masuk"),
            ("other_urls", "[]"),
            ("username", "budi"),
            ("password", "rahasia"),
        ):
            secrets.seal(account, column, value)
        session.add(account)
        await session.commit()
    member = await sign_in("a_member")
    await verified(member, database)
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: ScriptedLlm(command()))

    await say(database, "Rani, tolong buatkan caption acara besok")
    reply = await say(database, "ya")
    assert reply.startswith("Tugas dibuat untuk Rani"), reply
    async with database() as session:
        task = await session.scalar(select(Task))
        assert task.app["account_id"] == str(account.id)


async def test_free_chat_uses_real_state_when_nothing_waits(
    world, sign_in, database, queued_tasks, monkeypatch
):
    """Tanpa pekerjaan yang menunggu, role mengobrol; ia tahu perintah terakhir gagal."""
    [agent] = await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    async with world.sessions() as session:
        session.add(
            WaCommand(
                organization_id=world.organizations["a"].id,
                member_id=world.members["a_member"].id,
                agent_id=uuid.UUID(agent),
                kind="task",
                status="failed",
                title="Daftar jabatan",
                message="Lengkapi isian wajib: Produk",
            )
        )
        await session.commit()
    unclear = {"intent": "unclear", "code": "", "note": "", "confidence": 0.2}
    chat = ScriptedLlm({"answer": "Tidak ada yang menunggu. Mau saya ulang?", "needed": ""})
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: ScriptedLlm(unclear))
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: chat)

    reply = await say(database, "ya")
    assert reply.startswith("*Rani:* Tidak ada yang menunggu"), reply
    prompt = chat.prompt(0)
    assert "Daftar jabatan: gagal dibuat (Lengkapi isian wajib: Produk)" in prompt
    assert "jangan mengarang kode" in chat.calls[0][1].lower()


async def test_agreeing_remark_with_nothing_waiting_is_chat_not_a_stock_reply(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    approve = {"intent": "approve", "code": "", "note": "", "confidence": 0.9}
    chat = ScriptedLlm({"answer": "Iya, datanya memang kosong.", "needed": ""})
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: ScriptedLlm(approve))
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: chat)

    reply = await say(database, "ooh iya benar, masih kosong")
    assert reply.startswith("*Rani:* Iya, datanya memang kosong"), reply


async def test_cancel_and_unknown_role(world, sign_in, database, monkeypatch):
    await add_agents(world, "a", "Rani", "Tegar")
    member = await sign_in("a_member")
    await verified(member, database)
    llm = ScriptedLlm(command(), command(role="Budi"))
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)

    assert "*Tugas untuk Rani*" in await say(database, "Rani, buatkan caption")
    assert await say(database, "batal") == "Dibatalkan. Tidak ada yang dibuat."
    reply = await say(database, "Budi, buatkan caption")
    assert reply.startswith("Untuk role yang mana?") and "Rani, Tegar" in reply

    async with database() as session:
        assert (await session.scalar(select(Task.id))) is None


async def test_skill_and_connection_requests(world, sign_in, database, queued_skills, monkeypatch):
    [rani] = await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    llm = ScriptedLlm(
        command("skill", brief="Cara membuat SPJ perjalanan dinas"),
        command("skill", brief="Cara membuat SPJ perjalanan dinas"),
        command("connect", app="Google Drive", title="Sambungkan ke Google Drive"),
    )
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)

    # Cara kerja hanya oleh pemilik, admin, atau penanggung jawab role
    reply = await say(database, "Rani, pelajari cara membuat SPJ")
    assert "hanya bisa diminta pemilik, admin, atau penanggung jawab" in reply
    await set_agent(world, rani, owner_member_id=world.members["a_member"].id)
    assert "*Cara kerja baru untuk Rani*" in await say(database, "Rani, pelajari cara membuat SPJ")
    reply = await say(database, "oke")
    assert "menyusun cara kerjanya (C" in reply, reply
    async with database() as session:
        proposal = await session.scalar(select(SkillProposal))
        assert proposal.topic == "Cara membuat SPJ perjalanan dinas"
    assert queued_skills == [str(proposal.id)]

    reply = await say(database, "sambungkan Rani ke Google Drive")
    assert "Google Drive" in reply and "pengelola organisasi" in reply
    async with database() as session:
        request = await session.scalar(select(ToolRequest))
        assert request.requested == "Google Drive" and request.agent_id == uuid.UUID(rani)
        assert (
            await session.scalar(select(WaCommand).where(WaCommand.kind == "connect"))
        ).status == "done"


async def test_general_question_goes_to_the_internet_with_sources(
    world, sign_in, database, queued_tasks, monkeypatch
):
    from app.core.config import settings
    from app.services.search import free

    (rani,) = await add_agents(world, "a", "Rani")
    await set_agent(world, rani, web_search=True)
    member = await sign_in("a_member")
    await verified(member, database)
    unclear = {"intent": "unclear", "code": "", "note": "", "confidence": 0.2}
    llm = ScriptedLlm(
        unclear,
        {"answer": "Saya cek dulu.", "needed": "", "search": "libur nasional 2027"},
        {"answer": "Ada beberapa hari libur."},
    )
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(settings, "WEB_SEARCH_FREE", True)

    async def found(query):
        assert "Rani" not in query.split()[:3]
        source = {"title": "Libur", "url": "https://contoh.go.id/libur", "snippet": "17 hari"}
        return "ddg", [source]

    monkeypatch.setattr(free, "search", found)
    reply = await say(database, "libur nasional 2027 berapa hari?")
    assert reply.startswith("*Rani:* Ada beberapa hari libur."), reply
    assert "_Dari internet:_\nhttps://contoh.go.id/libur" in reply


async def test_a_greeting_is_never_turned_into_a_task(world, sign_in, database, monkeypatch):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    llm = ScriptedLlm(
        {"answer": "Halo juga!", "needed": "", "task_title": "Tugas lama", "task_brief": "Isi."}
    )
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)

    reply = await say(database, "hy rani")
    assert reply == "*Rani:* Halo juga!", reply
