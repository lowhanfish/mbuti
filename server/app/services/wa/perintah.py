"""
Perintah lewat WhatsApp (PLANNING 0.17 butir 1): selain memutuskan dan berdiskusi, pengguna bisa
meminta sesuatu yang baru, seperti mengobrol dengan asisten.

- **Tugas** untuk sebuah role dan **cara kerja baru** dirangkum dulu, lalu baru dijalankan sesudah
  pengirimnya membalas "ya". Perintah tidak pernah dijalankan dari tebakan: model harus yakin
  (`pahami.MIN_CONFIDENCE`), dan rangkuman berlaku 30 menit.
- **Sambungan** ke aplikasi lain dicatat untuk pengelola. Pemasangannya disetujui pengelola
  organisasi lewat WhatsApp begitu fitur sambungan tersedia.
- Hak aksesnya sama dengan di aplikasi: pemantau tidak memberi perintah; cara kerja baru hanya oleh
  pemilik, admin, atau penanggung jawab role.
- Kabar saat tugas selesai atau berhenti dikirim ke nomor pemberi perintah (`kabar`).
"""

import datetime
import re
import uuid

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.core.config import settings
from app.core.exceptions import AppException
from app.models import (
    Agent,
    Membership,
    ToolRequest,
    User,
    VaultAccount,
    WaCommand,
    WaNumber,
    WaRequest,
)
from app.models.base import utcnow
from app.services import audit, budget
from app.services.formation import usulan

EXPIRES = datetime.timedelta(minutes=30)
YES = {"ya", "iya", "yes", "ok", "oke", "okay", "boleh", "lanjut", "jalankan", "mulai", "setuju"}
NO = {"batal", "batalkan", "tidak", "jangan", "gak", "nggak", "enggak", "ga", "tak"}
# Balasan konfirmasi harus pendek; kalimat panjang dibaca ulang sebagai pesan biasa
MAX_CONFIRM_WORDS = 4
CONNECT_NOTE = "Sambungan diminta lewat WhatsApp"
NO_ROLE = (
    "Belum ada role di organisasi Anda, jadi belum ada yang bisa menjawab di WhatsApp. Buka "
    "menu *Manajer* di aplikasi web, sampaikan pekerjaannya, lalu setujui role yang diusulkan."
)
VIEWER = (
    "Pemantau tidak dapat memberi perintah. Minta pengelola organisasi mengubah hak akses Anda."
)


async def roles_for(session: AsyncSession, organization_id: uuid.UUID) -> list[Agent]:
    return list(
        await session.scalars(
            select(Agent)
            .where(Agent.organization_id == organization_id, Agent.deleted_at.is_(None))
            .order_by(func.lower(Agent.name))
        )
    )


def _match(roles: list[Agent], name: str) -> Agent | None:
    wanted = name.strip().lower()
    if not wanted:
        return roles[0] if len(roles) == 1 else None
    exact = [r for r in roles if r.name.lower() == wanted]
    if exact:
        return exact[0]
    near = [r for r in roles if wanted in r.name.lower() or r.name.lower() in wanted]
    return near[0] if len(near) == 1 else None


def _link(path: str) -> str:
    return settings.app_link(path)


async def _pending(session: AsyncSession, member_id: uuid.UUID) -> WaCommand | None:
    return await session.scalar(
        select(WaCommand)
        .where(
            WaCommand.member_id == member_id,
            WaCommand.status == "pending",
            WaCommand.created_at >= utcnow() - EXPIRES,
        )
        .order_by(WaCommand.created_at.desc())
        .limit(1)
    )


async def _cancel_pending(session: AsyncSession, member_id: uuid.UUID) -> None:
    for old in await session.scalars(
        select(WaCommand).where(WaCommand.member_id == member_id, WaCommand.status == "pending")
    ):
        old.status, old.decided_at = "cancelled", utcnow()


def _summary(command: WaCommand, agent: Agent) -> str:
    if command.kind == "skill":
        return (
            f"*Cara kerja baru untuk {agent.name}*\nTentang: {command.brief[:300]}\n\n"
            f"Balas *ya* agar {agent.name} menyusunnya. Usulannya saya kirim untuk Anda periksa, "
            "dan baru disimpan bila Anda setuju. Balas *batal* untuk membatalkan."
        )
    lines = [f"*Tugas untuk {agent.name}*", f"Judul: {command.title}"]
    if command.brief and command.brief != command.title:
        lines.append(f"Arahan: {command.brief[:400]}")
    lines += [
        "",
        "Balas *ya* untuk memulai, *batal* untuk membatalkan, atau tulis perbaikannya.",
    ]
    return "\n".join(lines)


async def propose(
    session: AsyncSession, number: WaNumber, member: Membership, wanted: dict
) -> tuple[str, str]:
    """Permintaan baru dari model: dirangkum untuk dikonfirmasi, atau dicatat (sambungan)."""
    if member.access_role == "viewer":
        return VIEWER, "refused"
    roles = await roles_for(session, member.organization_id)
    if not roles:
        return NO_ROLE, "clarify"
    agent = _match(roles, wanted.get("role", ""))
    if agent is None:
        names = ", ".join(r.name for r in roles)
        return (
            f"Untuk role yang mana? Role yang ada: {names}. Sebutkan namanya, mis. "
            f'"{roles[0].name}, tolong ..."',
            "clarify",
        )
    action = wanted.get("action", "task")
    brief = wanted.get("brief", "").strip()
    title = wanted.get("title", "").strip() or brief[:150]
    if action == "connect":
        app_name = wanted.get("app", "").strip() or "aplikasi lain"
        session.add(
            ToolRequest(
                organization_id=member.organization_id,
                agent_id=agent.id,
                skill_name=CONNECT_NOTE,
                requested=app_name[:80],
            )
        )
        session.add(
            WaCommand(
                organization_id=member.organization_id,
                member_id=member.id,
                number_id=number.id,
                agent_id=agent.id,
                kind="connect",
                status="done",
                title=f"Sambungan ke {app_name}"[:150],
                brief=brief,
                app_name=app_name[:80],
                decided_at=utcnow(),
            )
        )
        return (
            f"Dicatat: sambungkan {agent.name} ke {app_name}. Sambungan ke aplikasi lain sedang "
            "disiapkan di MBUTI. Begitu tersedia, pemasangannya disetujui pengelola organisasi "
            "lewat WhatsApp.",
            "command",
        )
    if action == "skill" and not usulan.can_decide(member, agent):
        return (
            f"Cara kerja baru untuk {agent.name} hanya bisa diminta pemilik, admin, atau "
            "penanggung jawab role itu.",
            "refused",
        )
    if action == "task" and agent.status != "active":
        state = "berstatus draf" if agent.status == "draft" else "dijeda"
        return f"{agent.name} sedang {state}. Aktifkan dulu di aplikasi.", "refused"
    if len(title) < 5:
        return (
            f"Apa yang perlu dikerjakan {agent.name}? Tulis permintaannya lebih lengkap.",
            "clarify",
        )
    await _cancel_pending(session, member.id)
    command = WaCommand(
        organization_id=member.organization_id,
        member_id=member.id,
        number_id=number.id,
        agent_id=agent.id,
        kind=action,
        status="pending",
        title=title[:150],
        brief=(brief or title)[:4000],
        app_name="",
    )
    session.add(command)
    return _summary(command, agent), "command"


async def answer_pending(
    session: AsyncSession, number: WaNumber, member: Membership, text: str
) -> tuple[str, str] | None:
    """
    Balasan pendek "ya" atau "batal" atas rangkuman perintah terakhir. None bila pesannya bukan
    itu, atau bila sesudah rangkuman ada persetujuan pekerjaan baru yang menunggu (balasan pendek
    lalu dianggap untuk pekerjaan itu).
    """
    command = await _pending(session, member.id)
    if command is None:
        return None
    words = re.findall(r"[a-z]+", text.lower())
    if not words or len(words) > MAX_CONFIRM_WORDS:
        return None
    newer = await session.scalar(
        select(WaRequest.id).where(
            WaRequest.member_id == member.id,
            WaRequest.status == "open",
            WaRequest.created_at > command.created_at,
        )
    )
    if newer:
        return None
    said = set(words)
    if said & NO:
        command.status, command.decided_at = "cancelled", utcnow()
        return "Dibatalkan. Tidak ada yang dibuat.", "command"
    if not said & YES:
        return None
    return await _execute(session, number, member, command)


async def _execute(
    session: AsyncSession, number: WaNumber, member: Membership, command: WaCommand
) -> tuple[str, str]:
    agent = await session.get(Agent, command.agent_id)
    command.decided_at = utcnow()
    if agent is None or agent.deleted_at is not None:
        command.status = "failed"
        return "Role itu sudah dihapus. Tidak ada yang dibuat.", "refused"
    user = await session.get(User, member.user_id)
    if command.kind == "skill":
        try:
            proposal = await usulan.start(session, agent, member, command.brief, number)
        except AppException as exc:
            command.status, command.message = "failed", exc.message[:300]
            return f"Cara kerja baru belum bisa disusun: {exc.message}", "refused"
        command.status, command.proposal_id = "done", proposal.id
        # Antrean dikirim sesudah commit oleh `masuk.handle`
        session.info["skill_enqueue"] = proposal.id
        audit.add_entry(
            session,
            action="role.cara_kerja",
            organization_id=member.organization_id,
            user=user,
            target=f"{proposal.code} untuk {agent.name} lewat WhatsApp",
        )
        return (
            f"Baik, {agent.name} menyusun cara kerjanya ({proposal.code}). Nanti saya kirim untuk "
            "Anda periksa; baru disimpan bila Anda setuju.",
            "command",
        )
    # Diimpor di sini: layanan tugas mengimpor mesin yang ikut memuat modul WhatsApp
    from app.api.v1.endpoints.admin.tugas import service as tugas  # noqa: PLC0415
    from app.api.v1.endpoints.admin.tugas.schema import TaskCreate  # noqa: PLC0415

    limits = await budget.read_settings(session, member.organization_id)
    # Dicatat sebelum rollback: sesudahnya objek kedaluwarsa dan tidak boleh dibaca lagi
    command_id = command.id
    # Role dengan satu akun aplikasi mengerjakannya di aplikasi itu, seperti pilihan akun di
    # halaman tugas; tanpa ini isian wajib formulir yang tidak bisa diisi lewat WhatsApp menolak
    owned = list(
        await session.scalars(select(VaultAccount.id).where(VaultAccount.agent_id == agent.id))
    )
    try:
        body = TaskCreate(
            title=command.title,
            brief=command.brief if command.brief != command.title else "",
            entry_agent_id=str(agent.id),
            budget_limit=limits.default_task_budget,
            app_account_id=str(owned[0]) if len(owned) == 1 else None,
        )
        command.status = "done"
        item = await tugas.create_task(session, CurrentMember(user, member), body)
    except (AppException, ValidationError) as exc:
        await session.rollback()
        reason = exc.message if isinstance(exc, AppException) else "Isian tugas belum lengkap."
        failed = await session.get(WaCommand, command_id)
        failed.status, failed.message, failed.decided_at = "failed", reason[:300], utcnow()
        return (
            f"Tugas belum bisa dibuat: {reason} Buat lewat aplikasi: {_link('/admin/tugas')}",
            "refused",
        )
    command = await session.get(WaCommand, command_id)
    command.task_id = uuid.UUID(item.id)
    audit.add_entry(
        session,
        action="tugas.buat",
        organization_id=member.organization_id,
        user=user,
        target=f"{command.title[:120]} lewat WhatsApp",
    )
    return (
        f"Tugas dibuat untuk {agent.name}: {command.title}. Saya kabari di sini saat selesai atau "
        f"berhenti. Pantau di aplikasi: {_link(f'/admin/tugas/{item.id}')}",
        "command",
    )


async def numbers_for_task(session: AsyncSession, task_id: uuid.UUID) -> list[WaCommand]:
    """Perintah yang membuat tugas ini, untuk kabar selesai atau berhenti."""
    return list(
        await session.scalars(
            select(WaCommand).where(WaCommand.task_id == task_id, WaCommand.number_id.is_not(None))
        )
    )
