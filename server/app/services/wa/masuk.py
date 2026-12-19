"""
Pesan masuk dari pemilik. Aturan yang dipegang di sini:

- Hanya nomor terverifikasi yang sah; pesan dari nomor lain dicatat dan tidak dijawab.
- Pekerjaan dikenali dari balasan (reply) pada pesan MBUTI atau dari kode (#SETUJU-K014).
- Tanpa keduanya, atau maksudnya tidak jelas, agen bertanya dengan menyebut pilihan. Ambigu tidak
pernah
  dianggap setuju: pekerjaan ditahan.
- Persetujuan hanya berlaku untuk versi yang disebut oleh kode itu; versi lama dijawab dengan
penjelasan.
"""

import datetime
import logging
import re

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.exceptions import AppException, ConflictException
from app.models import (
    Agent,
    Approval,
    SkillProposal,
    Task,
    User,
    WaDelegation,
    WaMessage,
    WaRequest,
)
from app.models.base import utcnow
from app.services import audit
from app.services.engine import app_work, approvals
from app.services.formation import usulan
from app.services.wa import (
    diskusi,
    gambar,
    jawab,
    kabar,
    lihat,
    manajer,
    otp,
    outbox,
    pahami,
    parse,
    permintaan,
    tampilan,
)
from app.services.wa.channel import Inbound, get_channel

logger = logging.getLogger("mbuti.wa")
VERB = {"approved": "menyetujui", "rejected": "menolak", "revise": "meminta revisi"}


async def _label(session: AsyncSession, request: WaRequest) -> str:
    task = await session.get(Task, request.task_id)
    return f'{request.code}: "{task.title[:60] if task else "?"}" (versi {request.version})'


async def _choices(session: AsyncSession, requests: list[WaRequest]) -> str:
    if not requests:
        return "Tidak ada pekerjaan yang menunggu persetujuan Anda saat ini."
    lines = [f"{i}. {await _label(session, r)}" for i, r in enumerate(requests, 1)]
    return (
        f"Pekerjaan mana yang Anda maksud? Ada {len(requests)} yang menunggu:\n"
        + "\n".join(lines)
        + "\n\nSebut kodenya atau balas (reply) pesan pekerjaannya, mis.:\n"
        + tampilan.choices(requests[0].code)
    )


async def _target(
    session: AsyncSession, member_id, inbound: Inbound, intent: parse.Intent
) -> tuple[WaRequest | None, str | None]:
    """Pekerjaan yang dimaksud, atau penjelasan mengapa belum bisa ditentukan."""
    by_reply = None
    if inbound.reply_to_ref:
        by_reply = await session.scalar(
            select(WaRequest)
            .join(WaMessage, WaMessage.request_id == WaRequest.id)
            .where(
                WaMessage.provider_ref == inbound.reply_to_ref,
                WaMessage.direction == "out",
                WaRequest.member_id == member_id,
            )
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
    by_code = None
    if intent.code:
        by_code = await session.scalar(
            select(WaRequest).where(WaRequest.code == intent.code, WaRequest.member_id == member_id)
        )
        if by_code is None:
            return None, f"Kode {intent.code} tidak dikenal untuk nomor ini."
    if by_reply and by_code and by_reply.id != by_code.id:
        return None, (
            f"Pesan Anda membalas {by_reply.code} tetapi menyebut {by_code.code}. "
            "Yang mana yang Anda maksud? Tulis ulang dengan satu kode."
        )
    return by_code or by_reply, None


# Pertanyaan atau permintaan lihat tanpa kode, saat tidak ada yang menunggu, dikaitkan ke
# pekerjaan terakhir nomor ini selama belum selama ini
RECENT = datetime.timedelta(days=3)


async def _permission_only(session: AsyncSession, request: WaRequest) -> bool:
    """Permintaan izin (akses akun atau menekan tombol): belum ada hasil yang bisa dilihat."""
    approval = await session.get(Approval, request.approval_id)
    return approval is not None and (
        permintaan.is_access(approval) or permintaan.is_press(approval)
    )


async def _current(
    session: AsyncSession, member_id, number_id, viewing: bool = False
) -> tuple[WaRequest | None, str]:
    """
    Pekerjaan yang dibicarakan bila pesan tidak menyebutnya: satu-satunya yang menunggu, atau bila
    tidak ada yang menunggu, pekerjaan terakhir yang sudah diputuskan ("diteruskan ke siapa?").
    Untuk permintaan melihat hasil, permintaan izin yang menunggu dilewati: izin bukan hasil,
    dan hasil yang dimaksud adalah pekerjaan terakhir (mis. tugas yang baru selesai).
    """
    waiting = await permintaan.open_for_member(session, member_id)
    if viewing:
        waiting = [w for w in waiting if not await _permission_only(session, w)]
    if len(waiting) == 1:
        return waiting[0], ""
    if waiting:
        return None, await _choices(session, waiting)
    recent = await session.scalar(
        select(WaRequest)
        .where(
            WaRequest.member_id == member_id,
            WaRequest.number_id == number_id,
            WaRequest.status == "decided",
            WaRequest.decided_at >= utcnow() - RECENT,
        )
        .order_by(WaRequest.decided_at.desc())
        .limit(1)
    )
    if recent is not None:
        return recent, ""
    return None, await _choices(session, [])


async def _explain_closed(session: AsyncSession, request: WaRequest) -> str:
    if request.status == "superseded":
        newer = await session.scalar(
            select(WaRequest)
            .where(
                WaRequest.task_id == request.task_id,
                WaRequest.member_id == request.member_id,
                WaRequest.agent_id == request.agent_id,
                WaRequest.status == "open",
            )
            .order_by(WaRequest.created_at.desc())
            .limit(1)
        )
        tail = (
            f"\n\nVersi terbaru: {await _label(session, newer)}. Periksa lalu putuskan:\n"
            + tampilan.choices(newer.code)
            if newer
            else ""
        )
        return (
            f"{request.code} (versi {request.version}) sudah diganti versi baru; persetujuan untuk "
            f"versi lama tidak berlaku dan tidak dicatat.{tail}"
        )
    if request.status == "decided":
        approval = await session.get(Approval, request.approval_id)
        verb = VERB.get(approval.status, "memutuskan") if approval else "memutuskan"
        return f"{request.code} sudah diputuskan sebelumnya ({verb}). Tidak ada yang diubah."
    return f"{request.code} sudah tidak berlaku karena pekerjaannya dihentikan."


async def handle(
    sessions: async_sessionmaker[AsyncSession], inbound: Inbound, channel: str
) -> str | None:
    """Memproses satu pesan masuk. Mengembalikan balasan yang diantrekan (untuk uji), atau None."""
    async with sessions() as session:
        if inbound.provider_ref:
            seen = await session.scalar(
                select(WaMessage.id).where(
                    WaMessage.direction == "in",
                    WaMessage.provider_ref == inbound.provider_ref,
                    WaMessage.channel == channel,
                )
            )
            if seen:
                return None
        found = await permintaan.owner_of_number(session, inbound.phone)
        message = WaMessage(
            organization_id=found[1].organization_id if found else None,
            direction="in",
            phone=inbound.phone,
            body=otp.mask(inbound.text)[:2000],
            channel=channel,
            status="received",
            provider_ref=inbound.provider_ref or None,
            reply_to_ref=inbound.reply_to_ref,
            outcome="unverified" if not found else None,
        )
        if found:
            message.attachment = gambar.keep(found[1].organization_id, inbound)
        session.add(message)
        # Pesan masuk dicatat lebih dulu agar tetap ada walau pemrosesannya dibatalkan
        await session.commit()
        if not found:
            # Nomor asing tidak dijawab: tidak ada yang dibocorkan dan tidak bisa dipakai membanjiri
            return None
        number, member = found
        organization_id, phone = member.organization_id, number.phone
        if channel == settings.WA_CHANNEL:
            # Seperti orang: pesan ditandai dibaca, lalu "sedang mengetik" selama balasan disusun.
            # Hanya untuk nomor terverifikasi; nomor asing tidak diberi tanda apa pun.
            await get_channel().typing(phone, inbound.provider_ref or None)
        # Kabar selesainya tugas akibat pesan ini sudah ada di balasan; tidak dikirim dua kali
        session.info["wa_replying_phone"] = phone
        reply, outcome = await _process(session, number, member, inbound, message)
        session.info.pop("wa_replying_phone", None)
        message.outcome = outcome
        # Diskusi dikaitkan ke pekerjaannya, agar tampil di halaman tugas
        request_id = session.info.pop("wa_request_id", None)
        if request_id:
            message.request_id = request_id
        proposal_id = session.info.pop("wa_proposal_id", None)
        message.proposal_id = proposal_id
        sent = outbox.queue(
            session,
            organization_id,
            phone,
            reply,
            reply_to_ref=inbound.provider_ref or None,
            request_id=request_id,
        )
        sent.proposal_id = proposal_id
        outbox.flush_later(session)
        drafting = session.info.pop("skill_enqueue", None)
        answered_run = session.info.pop("wa_run_enqueue", None)
        await session.commit()
    if drafting:
        usulan.enqueue(drafting)
    if answered_run:
        await app_work.enqueue_run(answered_run)
    outbox.trigger_delivery()
    return reply


async def _otp(session: AsyncSession, member, inbound: Inbound) -> tuple[str, str] | None:
    """Jawaban kode OTP untuk putaran aplikasi yang menunggu; None bila pesannya bukan itu."""
    tag = otp.TAG.search(inbound.text)
    code = digits = None
    if tag:
        code, digits = tag.group(1).upper(), tag.group(2)
    elif inbound.reply_to_ref and (found := otp.DIGITS.match(inbound.text)):
        replied = await session.scalar(
            select(WaMessage.body).where(
                WaMessage.provider_ref == inbound.reply_to_ref, WaMessage.direction == "out"
            )
        )
        match = (
            otp.CODE_IN_TEXT.search(replied or "")
            if "Kode OTP diperlukan" in (replied or "")
            else None
        )
        if match:
            code, digits = match.group(1), found.group(1)
    if not code:
        return None
    run = await otp.waiting_run(session, code)
    agent = await session.get(Agent, run.agent_id) if run else None
    if run is None or agent is None or agent.organization_id != member.organization_id:
        return f"Tidak ada permintaan kode {code} yang sedang menunggu.", "refused"
    if not otp.can_answer(member, agent.owner_member_id):
        return f"Kode {code} bukan untuk Anda.", "refused"
    if run.otp_encrypted:
        return f"Kode untuk {code} sudah diterima. Tunggu sebentar.", "refused"
    run.otp_encrypted = otp.sealed(run, digits)
    return f"Kode OTP diterima untuk {code}. Role melanjutkan masuk ke aplikasi.", "otp"


async def _read(session: AsyncSession, member, phone: str, inbound: Inbound) -> parse.Intent:
    """Tagar dibaca aturan pasti; kalimat bebas dipahami model, dengan aturan sebagai cadangan."""
    if parse.TAG.search(inbound.text):
        return parse.read(inbound.text)
    # Sapaan dikenali program, agar permintaan lama di riwayat tidak ikut terbawa
    if parse.is_greeting(inbound.text):
        return parse.Intent("discuss")
    member_id = member.id
    jobs = []
    for request in await permintaan.open_for_member(session, member_id):
        task = await session.get(Task, request.task_id)
        jobs.append(
            pahami.Job(
                request.code,
                task.title[:80] if task else "",
                str(request.shown.get("agent", "")),
                str(request.shown.get("question", "")),
            )
        )
    for proposal in await usulan.open_for_member(session, member_id):
        agent = await session.get(Agent, proposal.agent_id)
        jobs.append(
            pahami.Job(
                proposal.code,
                f"Cara kerja baru: {proposal.name}"[:80],
                agent.name if agent else "",
                "Simpan sebagai keterampilan baru?",
            )
        )
    replied = None
    if inbound.reply_to_ref:
        replied = await session.scalar(
            select(WaMessage.body).where(
                WaMessage.provider_ref == inbound.reply_to_ref, WaMessage.direction == "out"
            )
        )
    earlier = list(
        await session.execute(
            select(WaMessage.direction, WaMessage.body)
            .where(
                WaMessage.phone == phone,
                or_(
                    WaMessage.provider_ref.is_(None),
                    WaMessage.provider_ref != inbound.provider_ref,
                ),
            )
            .order_by(WaMessage.created_at.desc())
            .limit(10)
        )
    )
    history = [(row.direction, row.body) for row in reversed(earlier)]
    understood = await pahami.understand(inbound.text, jobs, history, replied)
    return understood or parse.read(inbound.text)


SAVE_WORDS = {"simpan", "disimpan", "simpankan"}


async def _proposal(
    session: AsyncSession, member, inbound: Inbound, intent: parse.Intent
) -> tuple[str, str] | None:
    """
    Pesan tentang usulan cara kerja (C001): lewat kode, balasan pada pesan usulannya, atau tanpa
    kode bila hanya ada satu usulan dan tidak ada persetujuan pekerjaan yang menunggu. None bila
    pesannya bukan tentang usulan.
    """
    words = set(re.findall(r"[a-z]+", inbound.text.lower()))
    proposal = None
    if intent.code and intent.code.startswith("C"):
        proposal = await usulan.by_code(session, member.organization_id, intent.code)
        if proposal is None:
            return f"Kode {intent.code} tidak dikenal.", "clarify"
    elif inbound.reply_to_ref:
        replied = await session.scalar(
            select(WaMessage.proposal_id).where(
                WaMessage.provider_ref == inbound.reply_to_ref, WaMessage.direction == "out"
            )
        )
        if replied:
            proposal = await session.get(SkillProposal, replied)
    if proposal is None and not intent.code:
        ready = await usulan.open_for_member(session, member.id)
        saving = bool(words & SAVE_WORDS)
        if len(ready) == 1 and (
            saving
            or (
                intent.kind == "decision"
                and not await permintaan.open_for_member(session, member.id)
            )
        ):
            proposal = ready[0]
    if proposal is None:
        return None
    session.info["wa_proposal_id"] = proposal.id
    agent = await session.get(Agent, proposal.agent_id)
    decision = intent.decision if intent.kind == "decision" else None
    if decision is None and words & SAVE_WORDS and not words & parse.CONDITIONAL:
        decision = "approved"
    if decision is None:
        if proposal.status == "ready" and agent is not None:
            return usulan.describe(proposal, agent, "Ini usulan cara kerjanya."), "view"
        return f"Cara kerja {proposal.code} sedang tidak menunggu keputusan.", "closed"
    try:
        said = await usulan.decide(session, proposal, member, decision, intent.note)
    except ConflictException as exc:
        return exc.message, "refused"
    # Keputusan lewat WhatsApp masuk jejak audit seperti keputusan lewat aplikasi
    audit.add_entry(
        session,
        action="role.cara_kerja",
        organization_id=member.organization_id,
        user=await session.get(User, member.user_id),
        target=f"{proposal.code} lewat WhatsApp: {VERB.get(decision, decision)}",
    )
    if proposal.status == "drafting":
        session.info["skill_enqueue"] = proposal.id
    return said, "decision"


# "Ya" yang lebih panjang dari ini dianggap membawa permintaan dan dibaca role juga
SHORT_YES = 5
FINISHED = ("completed", "failed", "cancelled")


async def _follows_up(session: AsyncSession, number, member, text: str) -> bool:
    """
    Permintaan yang menambahi pekerjaan yang sedang berjalan atau baru selesai dibicarakan dengan
    role-nya (yang melihat hasilnya), kecuali pesannya menyebut role lain.
    """
    run = await diskusi.working_run(session, member)
    if run is not None:
        agent_id = run.agent_id
    else:
        request = await session.scalar(
            select(WaRequest)
            .where(
                WaRequest.member_id == member.id,
                WaRequest.number_id == number.id,
                WaRequest.created_at >= utcnow() - RECENT,
            )
            .order_by(WaRequest.created_at.desc())
            .limit(1)
        )
        task = await session.get(Task, request.task_id) if request else None
        if task is None or task.status not in FINISHED:
            return False
        agent_id = request.agent_id
    return all(found == agent_id for found in await _named(session, member, text))


async def _named(session: AsyncSession, member, text: str) -> list:
    """Role organisasi yang disebut namanya dalam pesan."""
    words = set(re.findall(r"\w+", text.lower()))
    return list(
        await session.scalars(
            select(Agent.id).where(
                Agent.organization_id == member.organization_id,
                Agent.deleted_at.is_(None),
                func.lower(Agent.name).in_(words),
            )
        )
    )


async def _replies_to_work(session: AsyncSession, inbound: Inbound) -> bool:
    """
    Apakah ini balasan (geser) atas pesan tentang sebuah pekerjaan atau usulan cara kerja.
    Membalas pesan manajer adalah lanjutan percakapan biasa.
    """
    if not inbound.reply_to_ref:
        return False
    return bool(
        await session.scalar(
            select(WaMessage.id)
            .where(
                WaMessage.provider_ref == inbound.reply_to_ref,
                WaMessage.direction == "out",
                or_(WaMessage.request_id.is_not(None), WaMessage.proposal_id.is_not(None)),
            )
            .limit(1)
        )
    )


async def _for_manager(
    session: AsyncSession, number, member, inbound: Inbound, intent: parse.Intent
) -> bool:
    """
    Pintu umum adalah manajer. Yang tetap di jalur lama hanya yang jelas tentang satu pekerjaan:
    keputusan, melihat hasil, atau obrolan dengan role yang sedang atau baru mengerjakannya.
    """
    if parse.TAG.search(inbound.text) or intent.code or await _replies_to_work(session, inbound):
        return False
    if intent.kind == "view":
        return False
    if intent.kind == "request":
        return not await _follows_up(session, number, member, inbound.text)
    # Role yang disapa namanya menjawab sendiri (dengan dokumen dan pencarian internetnya)
    if await _named(session, member, inbound.text):
        return False
    if await permintaan.open_for_member(session, member.id):
        return False
    if await diskusi.working_run(session, member) is not None:
        return False
    if parse.is_greeting(inbound.text):
        return True
    recent, _ = await _current(session, member.id, number.id)
    return recent is None


async def _is_chat(
    session: AsyncSession,
    inbound: Inbound,
    intent: parse.Intent,
    request: WaRequest | None,
    waiting: list[WaRequest],
) -> bool:
    """
    Apakah pesan ini obrolan dengan role, bukan keputusan. Tagar, setuju, tolak, dan kalimat yang
    mungkin keputusan tetapi belum jelas tidak pernah diobrolkan: dibaca ketat.
    """
    if parse.TAG.search(inbound.text):
        return False
    if intent.kind in ("discuss", "request"):
        return True
    if intent.kind == "unknown":
        unsure = intent.code or (intent.why == "model belum yakin" and waiting)
        return not unsure
    if request is None and not waiting:
        # Terdengar seperti persetujuan ("iya benar") padahal tidak ada yang menunggu
        return True
    focus = request or (waiting[0] if len(waiting) == 1 else None)
    if focus is None or intent.kind != "decision" or intent.decision == "rejected":
        return False
    if intent.decision == "revise":
        # Yang sudah diputuskan tidak bisa direvisi lewat keputusan lagi: dibicarakan
        return focus.status == "decided" or await _permission_only(session, focus)
    # Izin akses yang disertai permintaan ("ya, tapi lihat dulu")
    approval = await session.get(Approval, focus.approval_id)
    return (
        focus.status == "open"
        and approval is not None
        and permintaan.is_access(approval)
        and len(inbound.text.split()) > SHORT_YES
    )


async def _chat(
    session: AsyncSession,
    number,
    member,
    inbound: Inbound,
    intent: parse.Intent,
    request: WaRequest | None,
    waiting: list[WaRequest],
) -> tuple[str, str] | None:
    """
    Dijawab role; pekerjaan yang diminta dirangkum untuk di-ya-kan. None berarti pesannya tetap
    persetujuan dan dilanjutkan sebagai keputusan.
    """
    if request is None and len(waiting) == 1:
        request = waiting[0]
    elif request is None and not waiting:
        request, _ = await _current(session, member.id, number.id)
    # Hanya "ya" atas sesuatu yang benar-benar menunggu yang bisa menjadi keputusan
    approving = (
        intent.kind == "decision"
        and intent.decision == "approved"
        and request is not None
        and request.status == "open"
    )
    if request is not None and request.status not in ("open", "decided"):
        return await _explain_closed(session, request), "closed"
    said = await diskusi.talk(
        session,
        member,
        number,
        inbound.text,
        intent.standalone or inbound.text,
        inbound.provider_ref or None,
        request,
    )
    wanted = session.info.pop("wa_follow_up", False)
    permitted = session.info.pop("wa_permit", False)
    if not said:
        if approving:
            return None
        if request is None or request.status != "open":
            return await manajer.forward(session, number, member, inbound.text)
        session.info["wa_request_id"] = request.id
        return (
            "Maaf, saya belum sempat menjawab itu; coba kirim lagi sebentar lagi ya. "
            f"Oh ya, {await _label(session, request)} masih menunggu keputusan Anda (tidak "
            f"diteruskan sebelum Anda menjawab):\n{tampilan.choices(request.code)}",
            "clarify",
        )
    if request is not None:
        session.info["wa_request_id"] = request.id
    if permitted:
        try:
            await approvals.apply_decision(
                session,
                member.organization_id,
                member,
                request.approval_id,
                "approved",
                "",
                channel="whatsapp",
                message=inbound.text,
                phone=number.phone,
            )
        except AppException as exc:
            await session.rollback()
            return f"Belum bisa dicatat untuk {request.code}: {exc.message}", "refused"
        return said, "decision"
    if approving:
        # Tetap persetujuan menurut pembaca maksud; perubahan yang sempat dicatat ikut tersimpan
        return None
    if wanted:
        # Role tidak membuat tugas sendiri; permintaannya disampaikan ke manajer
        proposed, outcome = await manajer.forward(session, number, member, inbound.text)
        return f"{said}\n\n{proposed}", outcome
    return said, "discuss"


async def _process(
    session: AsyncSession, number, member, inbound: Inbound, message: WaMessage
) -> tuple[str, str]:
    answered = await _otp(session, member, inbound)
    if answered:
        return answered
    if inbound.media == "document":
        return await manajer.forward_skill(session, number, member, inbound)
    # Gambar, atau perintah memakai gambar yang baru dikirim
    pictured = await gambar.handle(session, member, inbound, message)
    if pictured:
        return pictured
    # "ya" atau "batal" atas usulan manajer
    confirmed = await manajer.confirm(session, number, member, inbound.text)
    if confirmed:
        return confirmed
    # Tugas rutin diurus manajer, sekalipun menyebut role atau role sedang bertanya
    if (
        manajer.about_routine(inbound.text)
        and not parse.TAG.search(inbound.text)
        and not await _replies_to_work(session, inbound)
    ):
        return await manajer.forward(session, number, member, inbound.text)
    # Jawaban atas pertanyaan role yang sedang bekerja di aplikasi
    asked = await jawab.find(session, member.id, number.phone, inbound)
    if asked:
        return await jawab.apply(session, member, *asked)
    # Manajer baru saja bertanya atau mengusulkan: pesan ini jawabannya
    if not parse.TAG.search(inbound.text) and not await _replies_to_work(session, inbound):
        if await manajer.talking(session, member):
            return await manajer.forward(session, number, member, inbound.text)
    intent = await _read(session, member, number.phone, inbound)
    about_proposal = await _proposal(session, member, inbound, intent)
    if about_proposal:
        return about_proposal
    member_id, organization_id, number_phone = member.id, member.organization_id, number.phone
    request, problem = await _target(session, member_id, inbound, intent)
    waiting = await permintaan.open_for_member(session, member_id)
    if await _for_manager(session, number, member, inbound, intent):
        return await manajer.forward(session, number, member, inbound.text)
    if problem:
        return problem, "clarify"
    if request is not None and request.status == "open" and intent.kind != "view":
        approval = await session.get(Approval, request.approval_id)
        if approval is not None and permintaan.is_question(approval):
            session.info["wa_request_id"] = request.id
            return (
                f"{request.code} adalah pertanyaan, bukan persetujuan. Balas (reply) pesan "
                f"pertanyaannya dengan jawaban Anda, atau tulis #JAWAB-{request.code} <jawaban>.",
                "clarify",
            )
    if intent.kind != "view" and await _is_chat(session, inbound, intent, request, waiting):
        chatted = await _chat(session, number, member, inbound, intent, request, waiting)
        if chatted:
            return chatted
    if intent.kind == "view":
        if not intent.code and not inbound.reply_to_ref:
            current, _ = await _current(session, member_id, number.id, viewing=True)
            task = await lihat.newer_task(session, member_id, current)
            if task is not None:
                sent = await lihat.send_task(session, number, member, task, intent.wanted)
                return sent, "view"
        if request is None:
            request, choices = await _current(session, member_id, number.id, viewing=True)
            if request is None:
                return choices, "clarify"
        if request.status not in ("open", "decided"):
            return await _explain_closed(session, request), "closed"
        session.info["wa_request_id"] = request.id
        return await lihat.send_result(
            session, number, member, request, await _label(session, request), intent.wanted
        )
    if request is None:
        return await _choices(session, waiting), "clarify"
    session.info["wa_request_id"] = request.id
    if request.status != "open":
        return await _explain_closed(session, request), "closed"
    label = await _label(session, request)
    if intent.kind == "unknown":
        return (
            f"Saya belum yakin maksud Anda untuk {label}. Pekerjaan ditahan dan tidak diteruskan. "
            f"Balas dengan kalimat yang jelas, atau salah satu:\n{tampilan.choices(request.code)}",
            "clarify",
        )
    decision = "approved" if intent.kind == "delegate" else intent.decision
    if intent.kind == "delegate":
        approval = await session.get(Approval, request.approval_id)
        if approval is None or approval.reason != "requires_approval":
            return (
                'Pesan "kerjakan semuanya" hanya berlaku untuk persetujuan meneruskan hasil ke '
                f"role berikutnya. Untuk {label}:\n{tampilan.choices(request.code)}",
                "clarify",
            )
    if decision != "approved" and len(intent.note) < 5:
        return (
            f"Mohon sertakan catatannya (minimal 5 karakter) untuk {label}, mis. "
            f"#{'REVISI' if decision == 'revise' else 'TOLAK'}-{request.code} <catatan Anda>",
            "clarify",
        )
    if intent.kind == "delegate":
        exists = await session.scalar(
            select(WaDelegation.id).where(
                WaDelegation.task_id == request.task_id, WaDelegation.member_id == member.id
            )
        )
        if not exists:
            # Disimpan bersama keputusannya, agar relasi berikutnya sudah melihatnya
            session.add(WaDelegation(task_id=request.task_id, member_id=member.id))
    try:
        await approvals.apply_decision(
            session,
            organization_id,
            member,
            request.approval_id,
            decision,
            intent.note,
            channel="whatsapp",
            message=inbound.text,
            phone=number_phone,
        )
    except AppException as exc:
        await session.rollback()
        return f"Belum bisa dicatat untuk {label}: {exc.message}", "refused"
    if intent.kind == "delegate":
        return (
            f"Dicatat: Anda menyetujui {label} dan meminta semuanya dikerjakan dulu. "
            "Hasil akhirnya "
            "akan dilaporkan untuk Anda periksa sebelum tugas dinyatakan selesai.",
            "delegate",
        )
    task = await session.get(Task, request.task_id)
    state = await kabar.after_decision(session, task, member) if task else ""
    tail = {
        "approved": state,
        "revise": (
            f'Catatan: "{intent.note[:120]}". Role akan memperbaiki, lalu meminta persetujuan lagi.'
        ),
        "rejected": f'Alasan: "{intent.note[:120]}". {state}'.strip(),
    }[decision]
    return f"Dicatat: Anda {VERB[decision]} {label}. {tail}", "decision"
