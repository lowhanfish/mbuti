"""Permintaan persetujuan lewat WhatsApp: kode per pekerjaan dan versi, dibuat bersama Approval."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import (
    Agent,
    Approval,
    Membership,
    Task,
    TaskStep,
    WaNumber,
    WaRequest,
    WaRoleSetting,
)
from app.models.base import utcnow
from app.services.engine import routing
from app.services.wa import outbox
from app.services.wa.phone import masked

# Alasan yang bisa diputuskan lewat WhatsApp. Pertanyaan yang butuh jawaban teks (app_question)
# hanya diberi tahu tanpa kode karena tidak bisa dijawab dengan setuju atau tolak.
DECIDABLE = {
    "requires_approval",
    "escalate",
    "final_review",
    "app",
    "run_consult",
    "composed",
    "max_revisions",
}
# Alasan yang rinciannya bisa berisi data aplikasi atau dokumen: ringkasannya dibuat umum
GENERIC = {"app", "app_question", "composed", "max_revisions"}
OPEN = "open"


QUESTION = "app_question"
MAX_QUESTION = 400


def is_question(approval: Approval) -> bool:
    """Pertanyaan role saat bekerja di aplikasi: dijawab dengan kalimat, bukan setuju/tolak."""
    return approval.reason == QUESTION


def is_access(approval: Approval) -> bool:
    """Izin memakai akun brankas: pertanyaannya hanya nama akun dan judul tugas, aman dikirim."""
    return approval.reason == "app" and (approval.follow_up or {}).get("app_kind") == "access"


def is_press(approval: Approval) -> bool:
    """Izin menekan tombol di aplikasi luar; nama tombol bisa memuat data, jadi tidak dikirim."""
    return approval.reason == "app" and (approval.follow_up or {}).get("app_kind") != "access"


MAX_BRIEF = 400


def brief_line(task: Task) -> str:
    """Arahan tugas, ditulis pemberi tugas sendiri: supaya jelas apa yang akan dikerjakan."""
    brief = " ".join((task.brief or "").split())
    if not brief:
        return ""
    return "Tugasnya: " + (brief if len(brief) <= MAX_BRIEF else brief[:MAX_BRIEF].rstrip() + "…")


def code_for(approval: Approval) -> str:
    return f"K{approval.seq:03d}"


async def number_for(
    session: AsyncSession, member_id: uuid.UUID, agent_id: uuid.UUID | None
) -> WaNumber | None:
    """Nomor terverifikasi milik anggota: pilihan role bila ada, atau yang pertama diverifikasi."""
    if agent_id:
        chosen = await session.scalar(
            select(WaNumber)
            .join(WaRoleSetting, WaRoleSetting.number_id == WaNumber.id)
            .where(
                WaRoleSetting.agent_id == agent_id,
                WaNumber.member_id == member_id,
                WaNumber.status == "verified",
            )
        )
        if chosen:
            return chosen
    return await session.scalar(
        select(WaNumber)
        .where(WaNumber.member_id == member_id, WaNumber.status == "verified")
        .order_by(WaNumber.verified_at)
        .limit(1)
    )


def link_for(approval: Approval) -> str:
    return settings.app_link(f"/admin/persetujuan?id={approval.id}")


def compose(
    code: str,
    task: Task,
    agent_name: str,
    version: int,
    summary: str,
    link: str,
    decidable: bool,
    branch: str = "",
    access: bool = False,
    choices: list[dict] | None = None,
    asks: bool = False,
) -> str:
    """Hanya kode, ringkasan pendek, dan tautan. Isi dokumen tidak pernah masuk ke pesan."""
    if asks:
        lines = [
            f"[MBUTI] Pertanyaan {code}",
            f"Pekerjaan: {task.title[:80]} (versi {version})",
            f"Dari: {agent_name}" if agent_name else "",
            brief_line(task),
            f"Pertanyaan: {summary}",
            *[f"{c['no']}. {c['label'][:120]}" for c in choices or []],
            "Balas (reply) pesan ini dengan jawaban Anda"
            + (", atau dengan nomor pilihannya." if choices else "."),
            f"Bisa juga: #JAWAB-{code} <jawaban>",
            f"Buka di aplikasi: {link}",
        ]
        return "\n".join(line for line in lines if line)
    lines = [
        f"[MBUTI] Persetujuan {code}" if decidable else "[MBUTI] Pemberitahuan",
        f"Pekerjaan: {task.title[:80]} (versi {version})",
        f"Dari: {agent_name}" if agent_name else "",
        brief_line(task) if access else "",
        summary,
        branch,
        f"Buka di aplikasi: {link}" if access else f"Periksa dokumennya di aplikasi: {link}",
    ]
    if access:
        lines += [
            "Balas *ya* untuk mengizinkan atau *tidak* untuk menolak, atau tulis:",
            f"#SETUJU-{code}",
            f"#TOLAK-{code} <alasan>",
        ]
    elif decidable:
        lines += [
            "Balas pesan ini dengan kalimat Anda (setuju, minta revisi, atau tolak), atau tulis:",
            f"#SETUJU-{code}",
            f"#REVISI-{code} <catatan>",
            f"#TOLAK-{code} <alasan>",
            f"Ingin membaca hasilnya di WhatsApp dulu? Tulis #LIHAT-{code}",
        ]
    return "\n".join(line for line in lines if line)


async def author_label(session: AsyncSession, step: TaskStep | None) -> str:
    """
    Siapa yang mengirim hasil ini. Pada pemeriksaan, pemeriksanya beserta pembuat hasil yang
    diperiksa ("Koko (memeriksa hasil Kyo)"), agar pesan permintaan dan pesan hasil sama.
    """
    if step is None or step.agent_id is None:
        return ""
    name = (await session.get(Agent, step.agent_id)).name
    if step.kind == "review" and step.parent_step_id:
        maker = await session.get(TaskStep, step.parent_step_id)
        if maker is not None and maker.agent_id and maker.agent_id != step.agent_id:
            maker_name = (await session.get(Agent, maker.agent_id)).name
            return f"{name} (memeriksa hasil {maker_name})"
    return name


async def _branch_note(
    session: AsyncSession, task: Task, approval: Approval, maker: TaskStep | None
) -> str:
    """
    Satu hasil bisa diteruskan ke beberapa role, masing-masing dengan persetujuan sendiri. Tanpa
    keterangan ini pesannya tampak kembar dan mudah dikira tugas yang sama diminta dua kali.
    """
    follow = approval.follow_up or {}
    if follow.get("type") != "run_relation" or maker is None:
        return ""
    relations = await routing.outgoing(session, maker.agent_id, "complete", flow_id=task.flow_id)
    if len(relations) < 2:
        return ""
    siblings = [
        request.code
        for request, other in (
            await session.execute(
                select(WaRequest, Approval)
                .join(Approval, Approval.id == WaRequest.approval_id)
                .where(
                    WaRequest.task_id == task.id,
                    WaRequest.status == OPEN,
                    Approval.step_id == approval.step_id,
                    Approval.id != approval.id,
                )
                .order_by(Approval.seq)
            )
        ).all()
        if (other.follow_up or {}).get("type") == "run_relation"
    ]
    lines = [
        f"Hasil ini diteruskan ke {len(relations)} role; tiap jalur punya kode sendiri dan "
        "diputuskan terpisah. Menolak satu jalur tidak menghentikan jalur lain."
    ]
    if siblings:
        lines.append(f"Jalur lain dari hasil yang sama: {', '.join(siblings)}.")
    return "\n".join(lines)


async def on_approval_created(
    session: AsyncSession, task: Task, approval: Approval
) -> WaRequest | None:
    """Dipanggil setelah Approval dibuat; tanpa nomor terverifikasi, hanya lewat aplikasi."""
    if approval.requested_from_member_id is None:
        return None
    step = await session.get(TaskStep, approval.step_id) if approval.step_id else None
    agent_id = step.agent_id if step else None
    # Pada pemeriksaan, versi yang disetujui adalah versi hasil yang diperiksa
    maker = step
    if step is not None and step.kind == "review" and step.parent_step_id:
        maker = await session.get(TaskStep, step.parent_step_id) or step
    number = await number_for(session, approval.requested_from_member_id, agent_id)
    if number is None:
        return None
    agent = await session.get(Agent, maker.agent_id) if maker else None
    version = maker.attempt_no if maker else 1
    decidable = approval.reason in DECIDABLE
    access = is_access(approval)
    asks = is_question(approval)
    summary = (
        approval.question[:MAX_QUESTION]
        if asks
        else "Belum ada hasil. Kiken meminta izin menekan sebuah tombol di aplikasi; tombolnya "
        "bisa dilihat di aplikasi."
        if is_press(approval)
        else "Ada hasil yang menunggu keputusan Anda."
        if approval.reason in GENERIC and not access
        else approval.question[:200]
    )
    choices = ((approval.follow_up or {}).get("choices") or []) if asks else []
    code = code_for(approval)
    author = await author_label(session, step) if step is not None else ""
    branch = await _branch_note(session, task, approval, maker) if decidable else ""
    text = compose(
        code,
        task,
        author or (agent.name if agent else ""),
        version,
        summary,
        link_for(approval),
        decidable,
        branch,
        access,
        choices,
        asks,
    )
    request = None
    if decidable or asks:
        # Versi lama untuk pekerjaan dan role yang sama tidak berlaku lagi
        await session.execute(
            update(WaRequest)
            .where(
                WaRequest.task_id == task.id,
                WaRequest.member_id == approval.requested_from_member_id,
                WaRequest.agent_id == (agent.id if agent else None),
                WaRequest.status == OPEN,
                WaRequest.version < version,
            )
            .values(status="superseded")
        )
        request = WaRequest(
            organization_id=task.organization_id,
            approval_id=approval.id,
            task_id=task.id,
            agent_id=agent.id if agent else None,
            member_id=approval.requested_from_member_id,
            number_id=number.id,
            code=code,
            version=version,
            status=OPEN,
            shown={
                "text": text,
                "link": link_for(approval),
                "summary": summary,
                "question": approval.question[:300]
                if asks or approval.reason not in GENERIC
                else "",
                "version": version,
                "code": code,
                "agent": agent.name if agent else "",
                "task": task.title,
                "phone": masked(number.phone),
            },
        )
        session.add(request)
        await session.flush()
    outbox.queue(
        session,
        task.organization_id,
        number.phone,
        text,
        request_id=request.id if request else None,
    )
    return request


async def cancel_for_task(session: AsyncSession, task_id: uuid.UUID) -> None:
    """Tugas berhenti: permintaan yang masih terbuka tidak bisa dijawab lagi."""
    await session.execute(
        update(WaRequest)
        .where(WaRequest.task_id == task_id, WaRequest.status == OPEN)
        .values(status="cancelled")
    )


async def mark_decided(session: AsyncSession, approval_id: uuid.UUID) -> None:
    await session.execute(
        update(WaRequest)
        .where(WaRequest.approval_id == approval_id, WaRequest.status == OPEN)
        .values(status="decided", decided_at=utcnow())
    )


async def open_for_member(session: AsyncSession, member_id: uuid.UUID) -> list[WaRequest]:
    return list(
        await session.scalars(
            select(WaRequest)
            .where(WaRequest.member_id == member_id, WaRequest.status == OPEN)
            .order_by(WaRequest.created_at)
        )
    )


async def owner_of_number(session: AsyncSession, phone: str) -> tuple[WaNumber, Membership] | None:
    number = await session.scalar(
        select(WaNumber).where(WaNumber.phone == phone, WaNumber.status == "verified")
    )
    if number is None:
        return None
    member = await session.get(Membership, number.member_id)
    if member is None or member.status != "active":
        return None
    return number, member
