"""Persetujuan lewat WhatsApp: nomor, kode, balasan, ambigu, versi, delegasi, dan catatan."""

# ruff: noqa: F811  (fixture `office` diimpor dari test_tasks)

import base64
import datetime
import json
import uuid

from sqlalchemy import select, update

from app.core.config import settings
from app.models import (
    Approval,
    ApprovalRecord,
    DownloadLog,
    Membership,
    ResultDocument,
    WaMessage,
    WaNumber,
    WaRequest,
    WaRoleSetting,
)
from app.models.base import utcnow
from app.services.wa import (
    masuk,
    outbox,
    pengingat,
    perintah,
)
from app.services.wa.channel import GatewayChannel, Inbound
from tests.integration.tasks import (
    ScriptedLlm,
    create_task,
    decide,
    detail,
    pending,
    relate,
    run,
    work,
)
from tests.integration.test_tasks import office, set_agent  # noqa: F401
from tests.integration.world import add_agents

WA = "/api/v1/admin/whatsapp"
AK = "/api/v1/admin/akuntabilitas"
PHONE = "081234567890"
NORM = "6281234567890"


async def verified(client, database, phone: str = PHONE) -> str:
    response = await client.post(f"{WA}/nomor", json={"phone": phone})
    assert response.status_code == 201, response.text
    number = response.json()["data"]
    normal = number["phone"]
    code = await _code(database, normal)
    response = await client.post(f"{WA}/nomor/{number['id']}/verifikasi", json={"code": code})
    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "verified"
    return number["id"]


async def _code(database, phone: str) -> str:
    async with database() as session:
        body = await session.scalar(
            select(WaMessage.body)
            .where(WaMessage.direction == "out", WaMessage.phone == phone)
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
    return body.split(": ")[1][:6]


async def say(database, text: str, phone: str = NORM, reply_to: str | None = None) -> str | None:
    return await masuk.handle(
        database, Inbound(phone, text, f"in-{uuid.uuid4().hex[:10]}", reply_to), "mock"
    )


async def requests(database, status: str | None = None) -> list[WaRequest]:
    async with database() as session:
        query = select(WaRequest).order_by(WaRequest.created_at)
        if status:
            query = query.where(WaRequest.status == status)
        return list(await session.scalars(query))


async def outbound(database, request_id=None) -> list[WaMessage]:
    async with database() as session:
        query = select(WaMessage).where(WaMessage.direction == "out").order_by(WaMessage.created_at)
        if request_id:
            query = query.where(WaMessage.request_id == request_id)
        return list(await session.scalars(query))


async def gated_task(world, database, office, owner="a_member"):  # noqa: F811
    """Rani menyerahkan ke Tegar dengan izin pemilik; nomor pemilik sudah terverifikasi."""
    await set_agent(world, office["rani"], owner_member_id=world.members[owner].id)
    await relate(
        world, office["rani"], "handoff", office["tegar"], requires_approval=True, label="Teruskan"
    )
    task_id = await create_task(office["client"], office["rani"])
    return task_id


async def test_number_verification(world, sign_in, database):
    member = await sign_in("a_member")
    other = await sign_in("a_admin")

    response = await member.post(f"{WA}/nomor", json={"phone": "123"})
    assert response.status_code == 422
    response = await member.post(f"{WA}/nomor", json={"phone": "0812-3456-7890", "label": "HP"})
    assert response.status_code == 201, response.text
    number = response.json()["data"]
    assert number["phone"] == NORM and number["status"] == "pending"

    wrong = await member.post(f"{WA}/nomor/{number['id']}/verifikasi", json={"code": "000000"})
    assert wrong.status_code == 422
    code = await _code(database, NORM)
    ok = await member.post(f"{WA}/nomor/{number['id']}/verifikasi", json={"code": code})
    assert ok.status_code == 200 and ok.json()["data"]["status"] == "verified"

    # Nomor yang sudah terverifikasi tidak bisa diklaim anggota lain
    taken = await other.post(f"{WA}/nomor", json={"phone": PHONE})
    assert taken.status_code == 409
    # Nomor milik orang lain tidak bisa dihapus
    assert (await other.delete(f"{WA}/nomor/{number['id']}")).status_code == 403
    summary = (await member.get(WA)).json()["data"]
    assert [n["phone"] for n in summary["numbers"]] == [NORM] and summary["simulator"] is True


async def test_approval_by_code_confirms_and_records(
    world, sign_in, database, office, queued_tasks
):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    llm = ScriptedLlm(work("Draf rahasia berisi gaji pegawai [1]."), work("Tanda tangan [1]."))
    await run(database, task_id, llm)

    (req,) = await requests(database, "open")
    assert req.version == 1 and req.code.startswith("K")
    (message,) = await outbound(database, req.id)
    # Hanya kode, ringkasan pendek, dan tautan; isi dokumen tidak dikirim
    assert req.code in message.body and "/admin/persetujuan?id=" in message.body
    assert "gaji pegawai" not in message.body and message.phone == NORM
    assert f"#SETUJU-{req.code}" in message.body

    reply = await say(database, f"#SETUJU-{req.code}")
    assert reply.startswith("Dicatat: Anda menyetujui")
    assert f"{req.code}" in reply and "versi 1" in reply
    # Balasan menyebut keadaan sebenarnya, bukan kalimat tetap
    assert reply.endswith("Diteruskan ke Tegar.")
    await run(database, task_id, llm)
    assert (await detail(client, task_id))["status"] == "completed"
    # Kabar selesai sekali ke nomor pemilik, tanpa isi hasil
    (done,) = [m for m in await outbound(database) if "Tugas selesai" in m.body]
    assert done.phone == NORM and "Yang bekerja: Rani, Tegar" in done.body
    assert f"/admin/tugas/{task_id}" in done.body and "gaji pegawai" not in done.body

    async with database() as session:
        (record,) = (await session.scalars(select(ApprovalRecord))).all()
        assert (record.decision, record.channel, record.version, record.phone) == (
            "approved",
            "whatsapp",
            1,
            NORM,
        )
        assert record.message == f"#SETUJU-{req.code}"
        # Apa yang ditampilkan kepadanya tersimpan, tidak bergantung pada riwayat WhatsApp
        assert record.shown["text"] == message.body and record.shown["version"] == 1
        assert record.member_name == "A Member"
    shown = (await member.get(f"{AK}/persetujuan")).json()["data"]
    assert [r["code"] for r in shown] == [req.code]
    # Pesan yang sama (kiriman ganda dari kanal) tidak diproses dua kali
    refs = {m.provider_ref for m in await outbound(database)}
    assert len(refs) == len(await outbound(database))


async def test_reply_identifies_the_job_and_sentences_are_understood(
    world,
    sign_in,
    database,
    office,  # noqa: F811
):
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    llm = ScriptedLlm(work("Draf [1]."), work("Tanda tangan [1]."))
    await run(database, task_id, llm)
    (req,) = await requests(database, "open")
    (message,) = await outbound(database, req.id)

    # Tanpa kode dan tanpa balasan: ditanya, tidak diputuskan
    reply = await say(database, "oke saya setuju")
    assert "Pekerjaan mana" in reply and req.code in reply
    assert (await requests(database, "open"))[0].id == req.id

    # Balasan (reply) pada pesan MBUTI mengenali pekerjaannya; kalimat biasa dipahami
    reply = await say(database, "oke, saya setuju", reply_to=message.provider_ref)
    assert reply.startswith("Dicatat: Anda menyetujui")
    await run(database, task_id, llm)
    assert (await requests(database))[0].status == "decided"


async def test_ambiguous_messages_hold_the_job(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    llm = ScriptedLlm(work("Draf [1]."))
    await run(database, task_id, llm)
    (req,) = await requests(database, "open")

    for text in (
        f"setuju tapi ganti tanggalnya {req.code}",
        f"apakah sudah benar? {req.code}",
        f"tidak setuju {req.code} karena salah",
        f"hmm {req.code}",
    ):
        reply = await say(database, text)
        assert "belum yakin" in reply and "ditahan" in reply and f"#SETUJU-{req.code}" in reply
    # Revisi dan tolak tanpa catatan juga ditanya ulang
    assert "catatannya" in await say(database, f"#REVISI-{req.code}")
    assert "catatannya" in await say(database, f"#TOLAK-{req.code}")
    # Kode yang tidak dikenal
    assert "tidak dikenal" in await say(database, "#SETUJU-K999")

    (still,) = await requests(database, "open")
    task = await detail(client, task_id)
    assert still.id == req.id and task["status"] == "waiting_approval" and len(pending(task)) == 1
    async with database() as session:
        assert (await session.scalars(select(ApprovalRecord))).all() == []


async def test_two_jobs_on_one_number(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    task_a = await gated_task(world, database, office)
    task_b = await create_task(client, office["rani"], title="Surat kedua untuk dinas")
    llm = ScriptedLlm(work("Draf A [1]."), work("Draf B [1]."), work("Selesai A [1]."))
    await run(database, task_a, llm)
    await run(database, task_b, llm)
    first, second = await requests(database, "open")
    assert first.code != second.code

    # "oke" tanpa kode: menyebut kedua pilihan, tidak ada yang diputuskan
    reply = await say(database, "#SETUJU")
    assert first.code in reply and second.code in reply and "2 yang menunggu" in reply
    assert len(await requests(database, "open")) == 2

    # Kode memilih pekerjaan yang tepat; yang lain tetap menunggu
    reply = await say(database, f"#SETUJU-{second.code}")
    assert second.code in reply
    open_now = await requests(database, "open")
    assert [r.code for r in open_now] == [first.code]
    # Balasan pada pesan A tetapi menyebut kode B: bertentangan, ditanya
    (msg_a,) = await outbound(database, first.id)
    reply = await say(database, f"#SETUJU-{second.code}", reply_to=msg_a.provider_ref)
    assert "Yang mana" in reply or "sudah diputuskan" in reply


async def test_unverified_numbers_are_ignored(world, sign_in, database, office):  # noqa: F811
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    await run(database, task_id, ScriptedLlm(work("Draf [1].")))
    (req,) = await requests(database, "open")

    # Nomor asing, dan nomor yang baru didaftarkan tetapi belum diverifikasi
    assert await say(database, f"#SETUJU-{req.code}", phone="6289999999999") is None
    await (await sign_in("a_admin")).post(f"{WA}/nomor", json={"phone": "08111222333"})
    assert await say(database, f"#SETUJU-{req.code}", phone="628111222333") is None

    assert [r.status for r in await requests(database)] == ["open"]
    async with database() as session:
        rows = (await session.scalars(select(WaMessage).where(WaMessage.direction == "in"))).all()
        assert [m.outcome for m in rows] == ["unverified", "unverified"]
        assert (await session.scalars(select(ApprovalRecord))).all() == []
        approval = await session.scalar(select(Approval))
        assert approval.status == "pending"


async def test_old_version_does_not_approve_the_new_one(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    llm = ScriptedLlm(work("Draf awal [1]."), work("Draf rapi [1]."), work("Tanda tangan [1]."))
    await run(database, task_id, llm)
    (v1,) = await requests(database, "open")

    reply = await say(database, f"#REVISI-{v1.code} tambahkan tanggal rapat")
    assert "meminta revisi" in reply and "versi 1" in reply
    await run(database, task_id, llm)
    v2 = (await requests(database, "open"))[0]
    assert v2.code != v1.code and v2.version == 2

    # Persetujuan untuk kode lama tidak berlaku bagi versi baru
    reply = await say(database, f"#SETUJU-{v1.code}")
    assert "sudah diputuskan" in reply
    assert (await detail(client, task_id))["status"] == "waiting_approval"

    # Penggantian oleh versi baru dijelaskan, dengan kode terbaru
    async with database() as session:
        await session.execute(
            update(WaRequest).where(WaRequest.id == v1.id).values(status="superseded")
        )
        await session.commit()
    reply = await say(database, f"#SETUJU-{v1.code}")
    assert "sudah diganti versi baru" in reply and v2.code in reply and "versi 2" in reply

    assert "Dicatat" in await say(database, f"#SETUJU-{v2.code}")
    await run(database, task_id, llm)
    assert (await detail(client, task_id))["status"] == "completed"


async def test_delegation_until_the_end(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    (sari,) = await add_agents(world, "a", "Sari")
    task_id = await gated_task(world, database, office)
    await set_agent(world, office["tegar"], owner_member_id=world.members["a_member"].id)
    await relate(
        world, office["tegar"], "handoff", sari, requires_approval=True, label="Tanda tangan"
    )
    llm = ScriptedLlm(work("Draf [1]."), work("Periksa [1]."), work("Final [1]."))
    await run(database, task_id, llm)
    (req,) = await requests(database, "open")

    reply = await say(database, f"kerjakan semuanya, saya lihat di akhir {req.code}")
    assert "semuanya dikerjakan dulu" in reply
    await run(database, task_id, llm)

    # Tegar ke Sari berjalan tanpa bertanya; hasil akhir dilaporkan dulu ke pemilik
    task = await detail(client, task_id)
    assert task["status"] == "waiting_approval"
    assert [(s["agent"]["name"], s["status"]) for s in task["steps"]] == [
        ("Rani", "done"),
        ("Tegar", "done"),
        ("Sari", "done"),
    ]
    assert any("lihat di akhir" in e["message"] for e in task["events"])
    (final,) = pending(task)
    assert final["reason"] == "final_review"
    (last,) = await requests(database, "open")
    assert last.approval_id == uuid.UUID(final["id"])
    assert "Dicatat" in await say(database, f"#SETUJU-{last.code}")
    await run(database, task_id, llm)
    assert (await detail(client, task_id))["status"] == "completed"


async def test_owner_gate_holds_every_handoff(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    await set_agent(world, office["rani"], owner_member_id=world.members["a_member"].id)
    # Relasi tanpa izin sendiri; gerbang pemilik pada role-lah yang menahannya
    await relate(world, office["rani"], "handoff", office["tegar"], requires_approval=False)
    response = await member.put(f"{WA}/role/{office['rani']}", json={"owner_gate": True})
    assert response.status_code == 200, response.text
    task_id = await create_task(client, office["rani"])
    await run(database, task_id, ScriptedLlm(work("Draf [1].")))
    task = await detail(client, task_id)
    assert task["status"] == "waiting_approval" and len(pending(task)) == 1


async def test_stopped_task_cancels_the_request(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    await run(database, task_id, ScriptedLlm(work("Draf [1].")))
    (req,) = await requests(database, "open")
    assert (await client.post(f"/api/v1/admin/tugas/{task_id}/cancel", json={})).status_code == 200
    assert (await requests(database))[0].status == "cancelled"
    assert "tidak berlaku" in await say(database, f"#SETUJU-{req.code}")


async def test_role_number_and_sharing(world, sign_in, database, office):  # noqa: F811
    member = await sign_in("a_member")
    number_id = await verified(member, database)
    await set_agent(world, office["rani"], owner_member_id=world.members["a_member"].id)
    await set_agent(world, office["tegar"], owner_member_id=world.members["a_member"].id)
    for role in (office["rani"], office["tegar"]):
        # Satu nomor dipakai beberapa role
        response = await member.put(f"{WA}/role/{role}", json={"number_id": number_id})
        assert response.status_code == 200, response.text
    # Nomor orang lain tidak bisa dipasang pada role ini
    admin = await sign_in("a_admin")
    other = await admin.post(f"{WA}/nomor", json={"phone": "08555111222"})
    code = await _code(database, "628555111222")
    await admin.post(f"{WA}/nomor/{other.json()['data']['id']}/verifikasi", json={"code": code})
    bad = await admin.put(
        f"{WA}/role/{office['rani']}", json={"number_id": other.json()["data"]["id"]}
    )
    assert bad.status_code == 422
    # Anggota biasa tidak mengubah role orang lain
    viewer = await sign_in("a_viewer")
    assert (await viewer.put(f"{WA}/role/{office['rani']}", json={})).status_code == 403
    summary = (await member.get(WA)).json()["data"]
    rules = {r["agent_name"]: r["number_phone"] for r in summary["roles"]}
    assert rules["Rani"] == NORM and rules["Tegar"] == NORM
    async with database() as session:
        assert len((await session.scalars(select(WaRoleSetting))).all()) == 2


async def test_simulator_and_permissions(world, sign_in, database, office, monkeypatch):  # noqa: F811
    from app.api.v1.endpoints.admin.whatsapp import service as wa_service

    monkeypatch.setattr(wa_service, "session_factory", database)
    owner = office["client"]
    member = await sign_in("a_member")
    await verified(member, database)
    # Hanya pengelola yang boleh menyimulasikan pesan; anggota biasa tidak
    assert (
        await member.post(f"{WA}/tiruan/masuk", json={"phone": PHONE, "text": "halo"})
    ).status_code == 403
    response = await owner.post(f"{WA}/tiruan/masuk", json={"phone": PHONE, "text": "halo"})
    assert response.status_code == 200 and "belum sempat" in response.json()["data"]["reply"]
    monkeypatch.setattr(settings, "WA_CHANNEL", "official")
    denied = await owner.post(f"{WA}/tiruan/masuk", json={"phone": PHONE, "text": "halo"})
    assert denied.status_code == 403
    monkeypatch.setattr(settings, "WA_CHANNEL", "mock")
    # Isi pesan hanya terlihat pengelola
    assert (await member.get(f"{WA}/pesan")).status_code == 403
    assert (await owner.get(f"{WA}/pesan")).status_code == 200


async def test_reminder_is_rare(world, sign_in, database, office):  # noqa: F811
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    await run(database, task_id, ScriptedLlm(work("Draf [1].")))
    (req,) = await requests(database, "open")
    assert await pengingat.remind_open(database) == 0
    async with database() as session:
        await session.execute(
            update(WaRequest)
            .where(WaRequest.id == req.id)
            .values(created_at=utcnow() - datetime.timedelta(hours=30))
        )
        await session.commit()
    assert await pengingat.remind_open(database) == 1
    # Sekali saja, tidak diulang
    assert await pengingat.remind_open(database) == 0
    texts = [m.body for m in await outbound(database)]
    assert sum("Pengingat" in t for t in texts) == 1


async def test_official_webhook_signature_and_outbox(
    world, sign_in, database, office, monkeypatch, client
):  # noqa: F811

    import httpx
    from pydantic import SecretStr

    from app.services.wa.channel import get_channel

    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    await run(database, task_id, ScriptedLlm(work("Draf [1].")))
    (req,) = await requests(database, "open")

    # Kanal tidak resmi: kiriman tanpa rahasia ditolak, dengan rahasia diproses
    monkeypatch.setattr(settings, "WA_CHANNEL", "unofficial")
    monkeypatch.setattr(settings, "WA_GATEWAY_SECRET", SecretStr("rahasia"))
    get_channel.cache_clear()
    payload = json.dumps(
        {"from": NORM + "@s.whatsapp.net", "text": f"#SETUJU-{req.code}", "id": "W1"}
    )
    refused = await client.post("/api/v1/whatsapp/webhook/unofficial", content=payload)
    assert refused.status_code == 403
    assert (await requests(database))[0].status == "open"
    wrong_channel = await client.post(
        "/api/v1/whatsapp/webhook/official",
        content=payload,
        headers={"X-Gateway-Secret": "rahasia"},
    )
    assert wrong_channel.status_code == 404
    from app.api.v1.endpoints.whatsapp import route as webhook_route

    monkeypatch.setattr(webhook_route, "session_factory", database)
    accepted = await client.post(
        "/api/v1/whatsapp/webhook/unofficial",
        content=payload,
        headers={"X-Gateway-Secret": "rahasia"},
    )
    assert accepted.status_code == 200 and accepted.json() == {"received": 1}
    assert (await requests(database))[0].status == "decided"

    # Balasan konfirmasi antre dan terkirim lewat layanan tidak resmi
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "GW-1"})

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    count = await outbox.deliver_queued(database, channel)
    assert count >= 1 and any("Dicatat" in s["text"] for s in sent)
    get_channel.cache_clear()


async def test_responsibility_notice_and_download_log(world, sign_in, database, office):  # noqa: F811
    owner = office["client"]
    member = await sign_in("a_member")
    await set_agent(world, office["rani"], owner_member_id=world.members["a_member"].id)
    notice = (await member.get(f"{AK}/role/{office['rani']}/tanggung-jawab")).json()["data"]
    assert notice["required"] is True and notice["accepted"] is False
    assert "bertanggung jawab" in notice["text"] or "tanggung jawab" in notice["text"]
    accepted = (await member.post(f"{AK}/role/{office['rani']}/tanggung-jawab")).json()["data"]
    assert accepted["accepted"] is True
    # Pengelola yang bukan penanggung jawab tidak diwajibkan
    other = (await owner.get(f"{AK}/role/{office['rani']}/tanggung-jawab")).json()["data"]
    assert other["required"] is False

    document = (await owner.get(f"/api/v1/admin/pengetahuan/{office['document']}")).json()["data"]
    version_id = document["active_version"]["id"]
    download = await owner.get(
        f"/api/v1/admin/pengetahuan/{office['document']}/versions/{version_id}/file"
    )
    assert download.status_code == 200
    logs = (await owner.get(f"{AK}/unduhan")).json()["data"]
    assert [(entry["kind"], entry["file_name"]) for entry in logs] == [
        ("pengetahuan", "pedoman.md")
    ]
    assert (await member.get(f"{AK}/unduhan")).status_code == 403


async def test_web_decisions_are_recorded_too(world, sign_in, database, office):  # noqa: F811
    client = office["client"]
    member = await sign_in("a_member")
    task_id = await gated_task(world, database, office)
    llm = ScriptedLlm(work("Draf [1]."), work("Tanda tangan [1]."))
    await run(database, task_id, llm)
    (approval,) = pending(await detail(client, task_id))
    assert (await decide(member, approval["id"], "approved")).status_code == 200
    records = (await member.get(f"{AK}/persetujuan")).json()["data"]
    assert [(r["channel"], r["decision"], r["version"]) for r in records] == [
        ("web", "approved", 1)
    ]
    assert records[0]["shown"]["question"] == 'Boleh lanjut "Teruskan" ke Tegar?'
    assert records[0]["shown"]["output_sha256"]


async def test_app_otp_is_asked_and_answered_over_whatsapp(world, sign_in, database, office):
    from app.core import encryption
    from app.models import BrowserRun, Task, TaskStep
    from app.services.browser.records import otp_context
    from app.services.wa import otp

    member = await sign_in("a_member")
    await verified(member, database)
    await set_agent(world, office["rani"], owner_member_id=world.members["a_member"].id)
    task_id = await create_task(office["client"], office["rani"])
    async with database() as session:
        task = await session.get(Task, uuid.UUID(task_id))
        step_id = await session.scalar(select(TaskStep.id).where(TaskStep.task_id == task.id))
        run = BrowserRun(
            step_id=step_id,
            organization_id=task.organization_id,
            agent_id=uuid.UUID(office["rani"]),
            task_id=task.id,
            status="waiting_otp",
        )
        session.add(run)
        await session.flush()
        await otp.request(session, run, task)
        await session.commit()
        run_id, code = run.id, otp.code_for(run.id)
    (asked,) = [m for m in await outbound(database) if "Kode OTP diperlukan" in m.body]
    assert code in asked.body and "Jangan bagikan" in asked.body

    # Hanya pengelola atau penanggung jawab role yang boleh menjawab
    plain = type("Anggota", (), {"access_role": "member", "id": uuid.uuid4()})()
    assert otp.can_answer(plain, None) is False and otp.can_answer(plain, plain.id) is True
    assert "Tidak ada permintaan" in await say(database, "#OTP-O000000 123456")

    reply = await say(database, f"#OTP-{code} 482913")
    assert "Kode OTP diterima" in reply
    async with database() as session:
        saved = await session.get(BrowserRun, run_id)
        assert encryption.decrypt(saved.otp_encrypted, otp_context(run_id)) == "482913"
        bodies = [m.body for m in (await session.scalars(select(WaMessage))).all()]
    # Angka kode tidak tersimpan di catatan pesan
    assert not any("482913" in b or "111111" in b for b in bodies)
    # Kode kedua ditolak selama yang pertama belum dipakai
    assert "sudah diterima" in await say(database, f"#OTP-{code} 999999")

    # Hanya angka sebagai balasan pada pesan permintaan juga dikenali
    async with database() as session:
        saved = await session.get(BrowserRun, run_id)
        saved.otp_encrypted = None
        await session.commit()
    assert "Kode OTP diterima" in await say(database, "731456", reply_to=asked.provider_ref)


async def test_result_is_sent_only_when_asked_from_the_job_number(world, sign_in, database, office):  # noqa: F811
    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    llm = ScriptedLlm(work("Draf caption tentang layanan AI [1]."), work("Tanda tangan [1]."))
    await run(database, task_id, llm)
    (req,) = await requests(database, "open")
    (message,) = await outbound(database, req.id)
    # Hasil tidak ikut terkirim sendiri; pesannya menyebut cara memintanya
    assert "Draf caption" not in message.body and f"#LIHAT-{req.code}" in message.body

    # Diminta dengan kalimat: hasilnya dikirim, pekerjaan tetap menunggu keputusan
    reply = await say(database, "coba kirimkan dulu hasilnya, saya mau lihat")
    assert reply.startswith(f"*Hasil {req.code}*") and "Draf caption" in reply
    assert f"#SETUJU-{req.code}" in reply
    assert (await requests(database, "open"))[0].id == req.id
    async with database() as session:
        (log,) = (await session.scalars(select(DownloadLog))).all()
        assert log.kind == "hasil" and "WhatsApp" in log.file_name and log.task_id is not None

    # Diminta sebagai PDF padahal role hanya menulis teks: teksnya dicatat sebagai laporan, agar
    # keterampilan dokumen yang sudah ada yang membuat PDF-nya; diminta lagi tidak membuat ganda
    reply = await say(database, "coba generate dulu dalam bentuk pdf baru kirimkan ke saya")
    assert reply.startswith(f"*PDF {req.code}*") and "Draf caption" not in reply
    # Teks pengantar dulu, berkasnya menyusul
    last_two = (await outbound(database))[-2:]
    assert last_two[0].body.startswith(f"*PDF {req.code}*") and last_two[1].attachment
    await say(database, f"#LIHAT-{req.code} pdf")
    reply = await say(database, "konversi ke word juga ya")
    assert reply.startswith(f"*Word {req.code}*")
    # Excel dibuat role dari data lampiran, bukan dari teks: dijelaskan, tidak dibuat-buat
    reply = await say(database, "minta excelnya dong")
    assert "Excel hanya dibuat role dari data" in reply
    async with database() as session:
        (document,) = (await session.scalars(select(ResultDocument))).all()
    assert document.kind == "report" and document.needs_render and document.version == 1
    assert "Draf caption" in document.content["blocks"][0]["text"]
    sent = [m for m in await outbound(database, req.id) if m.attachment]
    assert [m.attachment["document_id"] for m in sent] == [str(document.id)] * 3
    assert [m.attachment["kind"] for m in sent] == ["pdf", "pdf", "docx"]
    assert (await requests(database, "open"))[0].id == req.id

    # Worker: berkasnya dibuat dulu oleh keterampilan laporan, lalu berkas yang diminta dikirim
    import httpx

    async with database() as session:
        for message in await session.scalars(
            select(WaMessage).where(WaMessage.id.in_([m.id for m in sent]))
        ):
            message.status = "queued"
        await session.commit()
    files = []

    def handler(request: httpx.Request) -> httpx.Response:
        files.append(json.loads(request.content))
        return httpx.Response(200, json={"id": f"GW-{len(files)}"})

    channel = GatewayChannel(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    assert await outbox.deliver_queued(database, channel) == 3
    data = [base64.b64decode(f["data"]) for f in sorted(files, key=lambda f: f["mimetype"])]
    assert data[0].startswith(b"%PDF") and data[-1].startswith(b"PK")
    async with database() as session:
        document = await session.get(ResultDocument, document.id)
        assert not document.needs_render and document.docx_path and document.pdf_path

    # Nomor lain milik orang yang sama tidak menerima hasil pekerjaan ini
    await verified(member, database, phone="081299990000")
    reply = await say(database, f"#LIHAT-{req.code}", phone="6281299990000")
    assert "hanya dikirim ke nomor yang menerima" in reply and "Draf caption" not in reply

    # Meminta lihat sambil menyetujui dianggap bertentangan: ditanya, tidak diputuskan
    reply = await say(database, f"kirim hasilnya lalu saya setuju {req.code}")
    assert "belum yakin" in reply
    assert (await requests(database, "open"))[0].id == req.id


async def test_owner_can_discuss_the_job_with_the_role(
    world, sign_in, database, office, monkeypatch
):  # noqa: F811
    from app.models import LlmCall, ToolRequest
    from app.services import budget
    from app.services.wa import diskusi, pahami

    member = await sign_in("a_member")
    await verified(member, database)
    task_id = await gated_task(world, database, office)
    await run(database, task_id, ScriptedLlm(work("Draf caption tentang layanan AI [1].")))
    (req,) = await requests(database, "open")

    question = {"intent": "question", "code": "", "note": "", "confidence": 0.9}
    llm = ScriptedLlm(
        question,
        {"answer": "Belum bisa dari saya, video masih direncanakan.", "needed": "video"},
        question,
        {"answer": "Judulnya saya buat pendek agar **mudah** dibaca.", "needed": ""},
    )
    monkeypatch.setattr(pahami, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(diskusi, "get_llm_provider", lambda: llm)

    # Dijawab role sendiri, dengan namanya; pekerjaan tetap menunggu keputusan
    reply = await say(database, "ini nanti bisa di jadikan video kan?")
    assert reply.startswith("*Rani:* Belum bisa dari saya")
    # Permintaan persetujuannya baru saja terkirim, jadi pengingat tidak ditempel
    assert "menunggu keputusan" not in reply
    assert (await requests(database, "open"))[0].id == req.id
    # Role diberi fakta dari sistem: rekan di alur tugas ini dan katalog MBUTI
    prompt = llm.prompt(1)
    assert "Tegar" in prompt and "ada di alur tugas ini" in prompt and "Media: video" in prompt
    assert "Draf caption tentang layanan AI" in prompt

    # Markdown dirapikan untuk WhatsApp
    reply = await say(database, "kenapa judulnya pendek?")
    assert reply == "*Rani:* Judulnya saya buat pendek agar *mudah* dibaca."

    async with database() as session:
        inbound = (
            await session.scalars(
                select(WaMessage)
                .where(WaMessage.outcome == "discuss")
                .order_by(WaMessage.created_at)
            )
        ).all()
        assert len(inbound) == 2 and all(m.request_id == req.id for m in inbound)
        calls = (await session.scalars(select(LlmCall).where(LlmCall.kind == "wa_diskusi"))).all()
        assert len(calls) == 2 and all(c.cost > 0 and c.task_id is None for c in calls)
        # Dicatat, tetapi tidak dihitung ke batas biaya organisasi
        usage = await budget.month_usage(session, calls[0].organization_id)
        assert usage.used == sum(
            c.cost for c in (await session.scalars(select(LlmCall))).all() if c.kind != "wa_diskusi"
        )
        (wanted,) = (await session.scalars(select(ToolRequest))).all()
        assert wanted.requested == "video" and wanted.status == "open"

    # Halaman tugas: percakapan per pekerjaan, lama ke baru
    talks = (await member.get(f"/api/v1/admin/tugas/{task_id}/diskusi-wa")).json()["data"]
    (talk,) = talks
    assert talk["code"] == req.code and talk["status"] == "open"
    bodies = [(m["direction"], m["body"][:20]) for m in talk["messages"]]
    assert ("in", "ini nanti bisa di ja") in bodies and ("out", "*Rani:* Judulnya say") in bodies
    assert talk["messages"][0]["direction"] == "out"  # permintaan persetujuan lebih dulu

    # Diputuskan, lalu ditanya tanpa kode: dijawab untuk pekerjaan terakhir, dengan keadaannya
    assert "Diteruskan ke Tegar." in await say(database, f"#SETUJU-{req.code}")
    await run(database, task_id, ScriptedLlm(work("Sudah diteruskan [1].")))
    llm.behaviours += [question, {"answer": "Sudah ke Tegar, dan tugasnya selesai.", "needed": ""}]
    reply = await say(database, "diteruskan ke siapa?")
    assert reply == "*Rani:* Sudah ke Tegar, dan tugasnya selesai."
    prompt = llm.prompt(5)
    assert "Keadaan tugas sekarang: selesai" in prompt and "Tegar mengerjakan: selesai" in prompt


async def test_greeting_without_any_role_is_answered_honestly(world, sign_in, database):
    owner = await sign_in("a_member")
    await verified(owner, database)

    reply = await say(database, "Assalamualaikum")
    assert reply.startswith("Belum ada role"), reply
    assert "Manajer" in reply


async def test_task_request_without_any_role_points_to_the_manager(world, sign_in, database):
    owner = await sign_in("a_member")
    await verified(owner, database)
    member = world.members["a_member"]

    async with database() as session:
        number = await session.scalar(select(WaNumber).where(WaNumber.member_id == member.id))
        row = await session.get(Membership, member.id)
        reply, outcome = await perintah.propose(
            session, number, row, {"action": "task", "role": "Evin", "brief": "surat undangan"}
        )
    assert reply.startswith("Belum ada role") and outcome == "clarify", reply
