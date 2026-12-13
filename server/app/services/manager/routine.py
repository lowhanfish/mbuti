"""
Tugas rutin lewat manajer (PLANNING 0.23l, tahap 3): buat, ubah, hentikan, lanjutkan, batalkan.

Model hanya menyebut maksudnya. Di sini dicari jadwalnya, diperiksa haknya, dan disusun usulannya
(`build_new`, `build_change`); sesudah disetujui, `apply` menjalankannya lewat layanan tugas rutin
yang sama dengan halamannya.
"""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import MANAGERS, CurrentMember
from app.core.exceptions import AppException, ConflictException
from app.models import Agent, Schedule, VaultAccount
from app.models.base import utcnow
from app.services.schedule import parsing
from app.services.schedule.planning import organization_calendar
from app.services.schedule.rules import ScheduleRule, occurrences, rule_text

ACTIONS = ("change", "pause", "resume", "cancel")
NOT_ALLOWED = "Anda tidak dapat mengubah tugas rutin itu."
UPCOMING = 3
STATUS_LABELS = {"draft": "draf", "active": "aktif", "paused": "dihentikan"}
# Kalimat tanpa kata ini tidak mengubah aturan cuti dan susulan yang sudah ada
KEPT_UNLESS = {"on_leave": r"cuti", "on_fail": r"susul"}


class Invalid(ValueError):
    """Permintaan tidak bisa dijadikan usulan; pesannya ditampilkan kepada pengguna."""


async def saved(session: AsyncSession, organization_id: uuid.UUID) -> list[tuple[Schedule, str]]:
    """Tugas rutin yang belum berakhir beserta nama rolenya."""
    rows = await session.execute(
        select(Schedule, Agent.name)
        .join(Agent, Agent.id == Schedule.entry_agent_id)
        .where(Schedule.organization_id == organization_id, Schedule.status != "ended")
        .order_by(Schedule.created_at)
    )
    return [(schedule, name) for schedule, name in rows]


async def lines(session: AsyncSession, organization_id: uuid.UUID) -> list[str]:
    """Daftar tugas rutin untuk dibaca model."""
    found = await saved(session, organization_id)
    if not found:
        return ["- (belum ada)"]
    calendar = await organization_calendar(session, organization_id)
    result = []
    for schedule, agent in found:
        rule = ScheduleRule.model_validate(schedule.rule)
        result.append(
            f"- {schedule.title} | {agent} | {_text(calendar, rule)} | "
            f"{STATUS_LABELS.get(schedule.status, schedule.status)}"
        )
    return result


def _text(calendar, rule: ScheduleRule) -> str:
    shift = calendar.shift_of(rule)
    return rule_text(rule, shift.name if shift else None)


async def _timing(
    session: AsyncSession, member: CurrentMember, rule: ScheduleRule, agent_id: str, notes: list
) -> dict:
    calendar = await organization_calendar(session, member.organization_id)
    key = uuid.UUID(agent_id) if agent_id else None
    upcoming = [
        o
        for o in occurrences(calendar.for_rule(rule, key), rule, utcnow(), UPCOMING)
        if o.status == "run"
    ]
    if not upcoming:
        raise Invalid("Jadwal itu tidak punya putaran lagi. Sebutkan hari dan jamnya lagi.")
    return {
        "rule": rule.model_dump(),
        "rule_text": _text(calendar, rule),
        "next": [f"{o.at:%d-%m-%Y %H.%M}" for o in upcoming],
        "notes": notes,
    }


async def _parse(session: AsyncSession, member: CurrentMember, sentence: str):
    calendar = await organization_calendar(session, member.organization_id)
    try:
        return await parsing.parse(session, member, calendar, sentence[:500])
    except AppException as exc:
        raise Invalid(exc.message) from exc


async def build_new(
    session: AsyncSession, member: CurrentMember, sentence: str, agent_id: str
) -> dict:
    """Bagian `routine` sebuah usulan tugas rutin baru. `agent_id` kosong untuk role baru."""
    parsed = await _parse(session, member, sentence)
    timing = await _timing(session, member, parsed.rule, agent_id, parsed.notes)
    return {"action": "create", "schedule_id": None, "permission": "", **timing}


async def permission(
    session: AsyncSession,
    member: CurrentMember,
    agent_id: str,
    account: VaultAccount | None,
) -> str:
    """Apa arti persetujuan usulan ini bagi izin akun aplikasi (izin cukup sekali)."""
    if account is None or (account.access_mode == "auto" and account.change_mode == "auto"):
        return ""
    agent = await session.get(Agent, uuid.UUID(agent_id))
    if agent.owner_member_id != member.membership.id:
        return (
            f"Izin memakai akun {account.name} akan diminta kepada penanggung jawabnya pada "
            "putaran pertama, sekali saja."
        )
    return (
        f"Dengan menyetujui, Anda mengizinkan {agent.name} masuk ke {account.name} dan menyimpan "
        "isian pada setiap putaran tanpa bertanya lagi. Menghapus tetap ditanyakan, pembayaran "
        "tidak pernah dijalankan. Izin diminta lagi bila isi pekerjaannya diubah."
    )


async def _pick(session: AsyncSession, member: CurrentMember, data: dict) -> tuple[Schedule, str]:
    found = await saved(session, member.organization_id)
    if not found:
        raise Invalid("Belum ada tugas rutin.")
    wanted = str(data.get("routine") or "").strip().lower()
    matches = [f for f in found if f[0].title.lower() == wanted] or [
        f for f in found if wanted and wanted in f[0].title.lower()
    ]
    role = str(data.get("role") or "").strip().lower()
    if role:
        matches = [f for f in matches if f[1].lower() == role] or matches
    if not matches and not wanted and len(found) == 1:
        matches = found
    if len(matches) != 1:
        listed = "; ".join(f"{s.title} ({name})" for s, name in matches or found)
        raise Invalid(f"Tugas rutin yang mana? Yang ada: {listed}.")
    return matches[0]


async def build_change(
    session: AsyncSession, member: CurrentMember, data: dict, asked: str = ""
) -> dict:
    """Usulan lengkap (tanpa status) untuk mengubah, menghentikan, melanjutkan, atau membatalkan."""
    action = data.get("routine_action")
    if action not in ACTIONS:
        raise Invalid("Mau diubah, dihentikan, dilanjutkan, atau dibatalkan?")
    schedule, name = await _pick(session, member, data)
    agent = await session.get(Agent, schedule.entry_agent_id)
    if member.access_role not in MANAGERS and agent.owner_member_id != member.membership.id:
        raise Invalid(NOT_ALLOWED)
    if action == "pause" and schedule.status != "active":
        raise Invalid(f"{schedule.title} memang sedang tidak berjalan.")
    if action == "resume" and schedule.status not in ("paused", "draft"):
        raise Invalid(f"{schedule.title} sedang berjalan.")

    old = ScheduleRule.model_validate(schedule.rule)
    title, brief, rule, notes = schedule.title, schedule.brief, old, []
    sentence = str(data.get("schedule") or "").strip()
    if action == "change":
        renamed = " ".join(str(data.get("title") or "").split())[:150]
        title = renamed if len(renamed) >= 5 else title
        brief = str(data.get("brief") or "").strip()[:4000] or brief
        if sentence:
            parsed = await _parse(session, member, sentence)
            kept = {
                key: getattr(old, key)
                for key, word in KEPT_UNLESS.items()
                if not re.search(word, sentence, re.I)
            }
            rule, notes = parsed.rule.model_copy(update=kept), parsed.notes
        # Model kadang tidak mengisi jadwalnya: kalimat pengguna dibaca utuh bersama jadwal lama
        if asked and not sentence and (title, brief) == (schedule.title, schedule.brief):
            parsed = await _parse(
                session,
                member,
                f"Jadwal lama: {rule_text(old)} Permintaan perubahan, yang menang atas jadwal "
                f"lama: {asked}",
            )
            kept = {
                key: getattr(old, key)
                for key, word in KEPT_UNLESS.items()
                if not re.search(word, asked, re.I)
            }
            rule, notes = parsed.rule.model_copy(update=kept), parsed.notes
        if (title, brief, rule) == (schedule.title, schedule.brief, old):
            raise Invalid(f"Apa yang diubah pada {schedule.title}?")
    routine = {"action": action, "schedule_id": str(schedule.id), "permission": ""}
    if action in ("change", "resume"):
        routine |= await _timing(session, member, rule, str(agent.id), notes)
    else:
        calendar = await organization_calendar(session, member.organization_id)
        routine |= {"rule": None, "rule_text": _text(calendar, rule), "next": [], "notes": []}
    account = None
    if schedule.app:
        account = await session.get(VaultAccount, uuid.UUID(schedule.app["account_id"]))
    content_changed = (title, brief) != (schedule.title, schedule.brief)
    if action == "change" and (
        content_changed or not schedule.app or not _granted(schedule, agent)
    ):
        routine["permission"] = await permission(session, member, str(agent.id), account)
    return {
        "agent_id": str(agent.id),
        "agent_name": name,
        "agent_title": agent.title,
        "title": title,
        "brief": brief,
        "app_name": account.name if account else None,
        "routine": routine,
    }


def _granted(schedule: Schedule, agent: Agent) -> bool:
    return bool(schedule.app) and schedule.app.get("access_by") == str(agent.owner_member_id)


async def apply(session: AsyncSession, member: CurrentMember, proposal: dict) -> tuple[str, str]:
    """
    Jalankan usulan yang disetujui lewat layanan tugas rutin (yang menyimpan transaksinya).
    Mengembalikan (balasan manajer, id jadwal).
    """
    from app.api.v1.endpoints.admin.tugas_rutin import service  # noqa: PLC0415
    from app.api.v1.endpoints.admin.tugas_rutin.schema import ScheduleRequest  # noqa: PLC0415

    routine = proposal["routine"]
    action, schedule_id, title = routine["action"], routine["schedule_id"], proposal["title"]
    if action == "pause":
        await service.pause(session, member, schedule_id)
        return (
            f"Tugas rutin {title} dihentikan sementara. Tugas yang sedang berjalan tidak ikut "
            "dihentikan. Minta saya melanjutkannya kapan saja.",
            schedule_id,
        )
    if action == "resume":
        await service.resume(session, member, schedule_id)
        return f"Tugas rutin {title} berjalan lagi.", schedule_id
    if action == "cancel":
        await service.end(session, member, schedule_id)
        return (
            f"Tugas rutin {title} dibatalkan dan tidak akan jalan lagi. Riwayatnya tetap ada.",
            schedule_id,
        )
    # action == "change"
    schedule = await service.managed(session, member, schedule_id)
    if schedule.status == "ended":
        raise ConflictException("Tugas rutin itu sudah berakhir.")
    paused = schedule.status == "paused"
    body = ScheduleRequest(
        title=title,
        brief=proposal["brief"],
        entry_agent_id=str(schedule.entry_agent_id),
        inputs=schedule.inputs,
        priority=schedule.priority,
        budget_limit=schedule.budget_limit,
        web_search=schedule.web_search,
        compose_mode=schedule.compose_mode,
        app_account_id=schedule.app["account_id"] if schedule.app else None,
        rule=routine["rule"],
        source_text=schedule.source_text,
        status="draft" if schedule.status == "draft" else "active",
    )
    await service.update_schedule(
        session, member, schedule_id, body, access_by=member.membership.id
    )
    if paused:
        await service.pause(session, member, schedule_id)
    return f"Tugas rutin {title} diperbarui: {routine['rule_text']}", schedule_id
