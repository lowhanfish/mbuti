"""WhatsApp memakai otak yang sama dengan halaman Manajer (PLANNING 0.23l tahap 4)."""

import datetime
import io
import uuid

from PIL import Image
from sqlalchemy import select

from app.models import (
    AuditLog,
    Letterhead,
    ManagerMessage,
    SkillProposal,
    Task,
    TaskStep,
    WaMessage,
    WaRequest,
)
from app.models.base import utcnow
from app.services.manager import chat
from app.services.wa import diskusi, kabar, masuk, pahami
from app.services.wa.channel import Inbound
from tests.integration.tasks import ScriptedLlm, review, run, work
from tests.integration.test_manager import letter_plan
from tests.integration.test_manager import say as answer
from tests.integration.test_manager import task as wants
from tests.integration.test_tasks import set_agent
from tests.integration.test_whatsapp import NORM, say, verified
from tests.integration.world import add_agents

REQUEST = {"intent": "request", "code": "", "note": "", "confidence": 0.9}


def brains(monkeypatch, manager, reader=None):
    monkeypatch.setattr(chat, "get_llm_provider", lambda: manager)
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: reader or ScriptedLlm(REQUEST))


async def test_request_is_proposed_by_the_manager_and_created_after_yes(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    manager = ScriptedLlm(wants(), wants(title="Caption acara Senin"))
    brains(monkeypatch, manager)

    reply = await say(database, "tolong buatkan caption acara besok")
    assert "*Caption acara besok*" in reply and "Balas *ya*" in reply, reply
    # Sesudah manajer mengusulkan, perbaikannya langsung ke manajer
    reply = await say(database, "judulnya acara Senin saja")
    assert "*Caption acara Senin*" in reply, reply
    reply = await say(database, "ya")
    assert reply.startswith("Tugas dibuat untuk Rani: Caption acara Senin"), reply
    async with database() as session:
        task = await session.scalar(select(Task))
        assert task.created_by_member_id == world.members["a_member"].id
        audit = await session.scalar(select(AuditLog).where(AuditLog.action == "tugas.buat"))
        assert "lewat WhatsApp" in audit.target
        # Satu riwayat dengan halaman Manajer
        assert len((await session.scalars(select(ManagerMessage.id))).all()) == 5
    assert queued_tasks == [str(task.id)]

    # Kabar selesai dikirim ke nomor tempat usulannya disampaikan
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
    assert "Tugas selesai" in sent.body


async def test_without_any_role_the_manager_proposes_new_ones_and_cancel_works(
    world, sign_in, database, monkeypatch
):
    owner = await sign_in("a_owner")
    await verified(owner, database)
    plan = {
        "name": "Surat undangan",
        "description": "Susun lalu periksa",
        "final_approval": True,
        "new_roles": [
            {
                "name": "Sari",
                "title": "Penyusun",
                "goal": "Menyusun surat dinas",
                "instructions": "Susun.",
            },
            {
                "name": "Bayu",
                "title": "Pemeriksa",
                "goal": "Memeriksa surat dinas",
                "instructions": "Periksa.",
            },
        ],
        "steps": [{"role": "Sari", "action": "work"}, {"role": "Bayu", "action": "review"}],
    }
    brains(monkeypatch, ScriptedLlm(answer("task", title="Surat undangan rapat", plan=plan)))

    reply = await say(database, "buatkan surat undangan rapat hari Senin")
    assert "Role baru:" in reply and "2. Bayu memeriksa" in reply, reply
    assert await say(database, "batal") == "Baik, dibatalkan. Tidak ada yang dibuat."
    async with database() as session:
        assert (await session.scalar(select(Task.id))) is None


async def test_greeting_goes_to_the_manager(world, sign_in, database, monkeypatch):
    member = await sign_in("a_member")
    await verified(member, database)
    brains(monkeypatch, ScriptedLlm(answer("chat", "Waalaikumsalam.")))

    assert await say(database, "assalamualaikum") == "Waalaikumsalam."


async def test_new_skill_is_asked_through_the_manager(
    world, sign_in, database, queued_skills, monkeypatch
):
    [rani] = await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    wanted = answer("skill", role="Rani", brief="Cara membuat SPJ perjalanan dinas")
    brains(monkeypatch, ScriptedLlm(wanted, wanted))

    # Cara kerja hanya oleh pemilik, admin, atau penanggung jawab role
    reply = await say(database, "Rani, pelajari cara membuat SPJ")
    assert "hanya bisa diminta pemilik" in reply, reply
    await set_agent(world, rani, owner_member_id=world.members["a_member"].id)
    reply = await say(database, "Rani, pelajari cara membuat SPJ")
    assert "menyusun cara kerjanya (C" in reply, reply
    async with database() as session:
        proposal = await session.scalar(select(SkillProposal))
        assert proposal.topic == "Cara membuat SPJ perjalanan dinas"
    assert queued_skills == [str(proposal.id)]


async def test_a_role_addressed_by_name_answers_with_the_internet(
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
    brains(monkeypatch, ScriptedLlm(), llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(settings, "WEB_SEARCH_FREE", True)

    async def found(query):
        source = {"title": "Libur", "url": "https://contoh.go.id/libur", "snippet": "17 hari"}
        return "ddg", [source]

    monkeypatch.setattr(free, "search", found)
    reply = await say(database, "Rani, libur nasional 2027 berapa hari?")
    assert reply.startswith("*Rani:* Ada beberapa hari libur."), reply
    assert "_Dari internet:_\nhttps://contoh.go.id/libur" in reply


async def test_replying_to_the_managers_message_stays_with_the_manager(
    world, sign_in, database, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    brains(monkeypatch, ScriptedLlm(wants(), wants(title="Caption acara Senin")))

    await say(database, "tolong buatkan caption acara besok")
    async with database() as session:
        sent = await session.scalar(
            select(WaMessage).order_by(WaMessage.created_at.desc()).limit(1)
        )
        sent.provider_ref = "out-manajer"
        await session.commit()
    reply = await say(database, "ganti judulnya jadi acara Senin", reply_to="out-manajer")
    assert "*Caption acara Senin*" in reply, reply


async def test_viewing_a_reviewed_result_shows_the_draft_and_the_review_note(
    world, sign_in, database, queued_tasks, monkeypatch
):
    owner = await sign_in("a_owner")
    await verified(owner, database)
    brains(monkeypatch, ScriptedLlm(letter_plan()))

    await say(database, "buatkan surat undangan")
    await say(database, "ya")
    async with database() as session:
        task_id = str(await session.scalar(select(Task.id)))
    await run(
        database,
        task_id,
        ScriptedLlm(work("Isi surat undangan."), review("approved", "Sudah sesuai.")),
    )
    async with database() as session:
        code = await session.scalar(select(WaRequest.code))

    reply = await say(database, f"#LIHAT-{code}")
    assert reply.index("Isi surat undangan.") < reply.index("*Catatan Tegar:*"), reply
    assert "Sudah sesuai." in reply


async def test_an_image_is_answered_honestly_and_can_become_the_letterhead(
    world, sign_in, database, monkeypatch
):
    owner = await sign_in("a_owner")
    await verified(owner, database)
    brains(monkeypatch, ScriptedLlm())
    png = io.BytesIO()
    Image.new("RGB", (40, 10), "white").save(png, "PNG")

    async def picture(text="", media="image"):
        inbound = Inbound(NORM, text, uuid.uuid4().hex, None, media, png.getvalue())
        return await masuk.handle(database, inbound, "mock")

    assert "belum bisa dibaca" in await picture(media="other")
    assert "*jadikan kop*" in await picture()
    async with database() as session:
        assert (await session.scalar(select(Letterhead.id))) is None
    reply = await say(database, "jadikan kop surat")
    assert "dipasang sebagai kop" in reply, reply
    assert "dipasang sebagai kop" in await picture("untuk kopnya pakai ini ya")
    async with database() as session:
        assert len((await session.scalars(select(Letterhead.id))).all()) == 1


async def test_a_member_cannot_change_the_letterhead(world, sign_in, database, monkeypatch):
    member = await sign_in("a_member")
    await verified(member, database)
    png = io.BytesIO()
    Image.new("RGB", (40, 10), "white").save(png, "PNG")
    inbound = Inbound(NORM, "jadikan kop", uuid.uuid4().hex, None, "image", png.getvalue())
    reply = await masuk.handle(database, inbound, "mock")
    assert "pemilik atau admin" in reply, reply


async def test_result_of_a_finished_task_is_sent_without_a_work_code(
    world, sign_in, database, queued_tasks, monkeypatch
):
    await add_agents(world, "a", "Rani")
    member = await sign_in("a_member")
    await verified(member, database)
    asked = answer("result", format="pdf", title="")
    brains(
        monkeypatch,
        ScriptedLlm(wants(), asked),
        ScriptedLlm(REQUEST, {"intent": "view", "code": "", "format": "text", "confidence": 0.9}),
    )
    await say(database, "tolong buatkan caption acara besok")
    await say(database, "ya")
    # Selesai tanpa persetujuan: tidak ada kode pekerjaan yang bisa dipakai memintanya
    async with database() as session:
        task = await session.scalar(select(Task))
        step = await session.scalar(select(TaskStep).where(TaskStep.task_id == task.id))
        step.status, step.output = "done", "Caption siap dipakai."
        task.status, task.completed_at = "completed", utcnow()
        await session.commit()

    reply = await say(database, "coba lihat hasil pdfnya?")
    assert reply.startswith("*PDF: Caption acara besok*"), reply
    async with database() as session:
        files = [
            m.attachment
            for m in await session.scalars(select(WaMessage))
            if m.attachment is not None
        ]
    assert [f["media"] for f in files] == ["application/pdf"], files

    # Sesudah percakapan dengan manajer basi, jalur lihat hasil tetap menemukan tugasnya
    async with database() as session:
        for message in await session.scalars(select(ManagerMessage)):
            message.created_at -= datetime.timedelta(hours=2)
        await session.commit()
    reply = await say(database, "kirim hasilnya")
    assert "Caption siap dipakai." in reply, reply
