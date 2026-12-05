"""Pertanyaan role yang bekerja di aplikasi, dikirim dan dijawab lewat WhatsApp."""

import uuid

from sqlalchemy import select

from app.models import BrowserRun, WaRequest
from tests.integration.tasks import detail, pending
from tests.integration.test_app_work import BrowserLlm, app, browse, chromium_installed, start  # noqa: F401
from tests.integration.test_whatsapp import outbound, say, verified


async def _question(database) -> WaRequest:
    async with database() as session:
        return await session.scalar(select(WaRequest).order_by(WaRequest.created_at.desc()))


async def test_question_is_sent_and_answered_from_whatsapp(
    world,
    sign_in,
    database,
    app,
    queued_runs,
    queued_tasks,  # noqa: F811
):
    owner = await sign_in("a_member")
    await verified(owner, database)
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    await browse(world, queued_runs, BrowserLlm(("fail", "Menu cetak tidak ada.")))

    request = await _question(database)
    [sent] = await outbound(database, request.id)
    assert f"[MBUTI] Pertanyaan {request.code}" in sent.body, sent.body
    assert "Menu cetak tidak ada." in sent.body and f"#JAWAB-{request.code}" in sent.body
    assert "Tugasnya: Carikan profil pegawai Budi Teladan." in sent.body

    # Kode persetujuan untuk pertanyaan tidak dicatat sebagai keputusan
    reply = await say(database, f"#SETUJU-{request.code}")
    assert "adalah pertanyaan, bukan persetujuan" in reply, reply
    assert queued_runs == []

    # Pesan biasa sesudah percakapan tentang pertanyaan itu adalah jawabannya
    reply = await say(database, "Coba menu Laporan Harian.")
    assert reply.startswith(f"Jawaban untuk {request.code} diteruskan ke Rani"), reply
    [run_id] = queued_runs
    async with database() as session:
        row = await session.get(BrowserRun, uuid.UUID(run_id))
        assert row.status == "queued"
        assert any("Coba menu Laporan Harian." in line for line in row.memory["history"])
        assert (await session.get(WaRequest, request.id)).status == "decided"
    task = await detail(owner, task_id)
    assert pending(task) == [] and task["status"] == "running"

    # Buntu lagi sesudah dijawab: tugas berhenti
    await browse(world, queued_runs, BrowserLlm(("fail", "Tetap tidak ada.")))
    task = await detail(owner, task_id)
    assert task["status"] == "failed", task["events"]


async def test_reply_to_the_question_and_answers_in_the_app_close_it(
    world,
    sign_in,
    database,
    app,
    queued_runs,
    queued_tasks,  # noqa: F811
):
    owner = await sign_in("a_member")
    await verified(owner, database)
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    await browse(world, queued_runs, BrowserLlm(("fail", "Menu cetak tidak ada.")))
    request = await _question(database)
    [sent] = await outbound(database, request.id)

    reply = await say(database, "pakai menu Laporan", reply_to=sent.provider_ref)
    assert reply.startswith(f"Jawaban untuk {request.code} diteruskan"), reply
    # Sudah dijawab: balasan berikutnya tidak diteruskan lagi
    reply = await say(database, "pakai menu lain", reply_to=sent.provider_ref)
    assert "Jawaban untuk" not in (reply or ""), reply
    assert len(queued_runs) == 1
