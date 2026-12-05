"""
Pemilik mengajak role berdiskusi lewat WhatsApp tentang pekerjaannya (PLANNING 0.15). Yang menjawab
role itu sendiri, dengan namanya ("*Kyo:* ..."), memakai instruksinya, hasil kerjanya, arahan tugas,
keterampilannya, dan percakapan terakhir.

Aturan yang dipegang:
- Diskusi tidak pernah keputusan. Keputusan tetap dibaca `pahami`/`parse` dan dicatat `masuk`.
- Kemampuan dicari berurutan: dirinya, role lain di alur tugas ini, role lain di organisasi,
  keterampilan MBUTI yang belum dipasang, lalu yang belum disediakan. Daftar keterampilan diambil
  dari sistem; kebutuhan yang tidak dimiliki siapa pun dicatat di `tool_requests`.
- Role hanya menyampaikan pilihan; tidak membuat tugas atau relasi sendiri.
- Biaya memakai model hemat dan tidak dihitung ke batas biaya organisasi (`FREE_KINDS` di
  `budget`), tetapi tetap dicatat di `llm_calls`. Dibatasi `DAILY_LIMIT` balasan per nomor per hari.
"""

import asyncio
import datetime
import logging
import time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException
from app.models import (
    Agent,
    AgentRelation,
    AgentSkill,
    Approval,
    LlmCall,
    Membership,
    Task,
    TaskStep,
    ToolRequest,
    WaMessage,
    WaNumber,
    WaRequest,
)
from app.models.base import utcnow
from app.services.formation import usulan
from app.services.llm.catalog import cost_in_rupiah
from app.services.llm.generation import LlmProvider, ModelFailed, ModelUnavailable, get_llm_provider
from app.services.tools.catalog import CATALOG, map_tool
from app.services.wa import kabar, pahami, tampilan

logger = logging.getLogger("mbuti.wa")

KIND = "wa_diskusi"
DAILY_LIMIT = 50
TIMEOUT_SECONDS = 30
# Pengingat keputusan tidak ditempel di setiap balasan: hanya bila belum disebut
# sekian pesan terakhir
REMIND_AFTER = 4

SYSTEM = """Anda adalah {name}, {title}, sebuah role AI di kantor MBUTI. Pemilik Anda
mengajak berdiskusi lewat WhatsApp tentang pekerjaan Anda yang sedang menunggu persetujuannya.
Jawab sebagai {name}.

Tujuan Anda: {goal}
Cara kerja Anda (ringkas):
{instructions}

Cara menjawab:
- Bahasa Indonesia yang wajar dan sopan, seperti rekan kerja; singkat (paling banyak sekitar 100
  kata).
- Untuk WhatsApp: boleh *tebal* atau _miring_ seperlunya; jangan memakai judul Markdown, tabel,
  atau "**".
- Jangan menulis nama Anda di awal; sistem yang menambahkannya.
- Jujur. Jangan mengarang hasil, angka, atau kemampuan. Bila tidak tahu, katakan.
- Anda TIDAK bisa mencatat keputusan. Jangan pernah berkata Anda menyetujui, meneruskan, atau
  merevisi sesuatu. Keadaan tugas yang SUDAH terjadi boleh disampaikan, hanya sesuai "Keadaan
  tugas" di bawah. Bila pemilik ingin perubahan, ajak ia menyampaikannya dengan jelas
  (mis. "tolong ganti ..."), maka akan dicatat sebagai revisi.
- Anda tidak membuat tugas, menyambungkan relasi, atau menambah keterampilan sendiri; hanya
  menyampaikan pilihan.

Bila diminta sesuatu yang bukan keahlian Anda, cari jalan berurutan dan sampaikan yang pertama
berlaku:
a. Anda punya keterampilannya: sanggupi.
b. Role lain yang ADA DI ALUR TUGAS INI punya: "bisa, nanti <nama> yang mengerjakan di langkah
   berikutnya".
c. Role lain di organisasi punya tetapi tidak di alur ini: sebut namanya; bisa lewat tugas baru
   untuknya, atau disambungkan di menu Relasi.
d. Tidak ada role yang punya, tetapi MBUTI menyediakan (status tersedia): sarankan menambahkannya
   ke role di menu Role > nama role > Bentuk.
e. MBUTI belum menyediakan (status direncanakan atau tidak ada): katakan masih direncanakan atau
   belum tersedia; tawarkan yang bisa dikerjakan sekarang.
Hanya pakai daftar keterampilan yang diberikan; jangan menganggap role punya keterampilan yang
tidak tercantum.

Cara kerja baru: bila yang diminta bisa dikerjakan dengan alat yang ada (atau dipelajari dari
internet) tetapi Anda belum punya cara kerjanya, tawarkan "mau saya susunkan cara kerja barunya?".
Cara kerja hanya disimpan bila pemilik menyetujui usulannya nanti.

needed: bila pemilik meminta kemampuan yang tidak dimiliki role mana pun (langkah d atau e), tulis
kemampuan itu dalam 1 sampai 3 kata (mis. "video"); selain itu kosong.

make_skill: bila pemilik MEMINTA atau MENYETUJUI agar Anda menyusun cara kerja atau keterampilan
baru (mis. "buatkan cara kerja untuk ...", "ya, susunkan"), tulis apa yang harus disusun dalam satu
kalimat; selain itu kosong. Jangan diisi bila pemilik hanya bertanya."""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "answer": {"type": "STRING"},
        "needed": {"type": "STRING"},
        "make_skill": {"type": "STRING"},
    },
    "required": ["answer", "needed"],
}

SUPPORT_LABEL = {
    "supported": "tersedia",
    "upcoming": "direncanakan",
    "substitute": "ada pengganti",
    "unsupported": "tidak ada",
}


def _tools_of(skills: list[AgentSkill]) -> list[str]:
    """Nama keterampilan dan alat katalog yang benar-benar didukung."""
    names = []
    for skill in skills:
        keys = [t.get("name") for t in skill.tools or [] if t.get("support") == "supported"]
        names.append(skill.name + (f" ({', '.join(k for k in keys if k)})" if keys else ""))
    return names


async def _skills(session: AsyncSession, agents: list[Agent]) -> dict:
    revisions = {a.active_revision_id: a.id for a in agents if a.active_revision_id}
    found: dict = {a.id: [] for a in agents}
    if revisions:
        rows = await session.scalars(
            select(AgentSkill)
            .where(AgentSkill.revision_id.in_(list(revisions)))
            .order_by(AgentSkill.sort_order)
        )
        for skill in rows:
            found[revisions[skill.revision_id]].append(skill)
    return found


async def _facts(session: AsyncSession, agent: Agent, task: Task) -> str:
    """Keterampilan role ini, rekan-rekannya, dan katalog MBUTI, dari sistem."""
    others = list(
        await session.scalars(
            select(Agent).where(
                Agent.organization_id == agent.organization_id,
                Agent.id != agent.id,
                Agent.status == "active",
            )
        )
    )
    skills = await _skills(session, [agent, *others])
    in_flow = set(
        await session.scalars(select(TaskStep.agent_id).where(TaskStep.task_id == task.id))
    ) | set(
        await session.scalars(
            select(AgentRelation.target_agent_id).where(
                AgentRelation.source_agent_id == agent.id, AgentRelation.deleted_at.is_(None)
            )
        )
    )
    own = _tools_of(skills[agent.id]) or ["(belum ada keterampilan khusus)"]
    lines = [
        "Semua role bisa menulis teks, dan hasilnya bisa dikirim sebagai PDF atau Word bila "
        "diminta.",
        f"Keterampilan Anda ({agent.name}): " + "; ".join(own),
        "",
        "Role lain di organisasi:",
    ]
    for other in others[:30]:
        where = "ada di alur tugas ini" if other.id in in_flow else "tidak di alur tugas ini"
        tools = "; ".join(_tools_of(skills[other.id])) or "(belum ada keterampilan khusus)"
        lines.append(f"- {other.name}, {other.title} [{where}]: {tools}")
    if not others:
        lines.append("- (tidak ada)")
    lines += ["", "Katalog keterampilan MBUTI (status):"]
    lines += [f"- {t.name}: {SUPPORT_LABEL[t.support]}. {t.description}" for t in CATALOG]
    return "\n".join(lines)


async def _history(session: AsyncSession, phone: str, skip_ref: str | None) -> list[WaMessage]:
    query = select(WaMessage).where(WaMessage.phone == phone)
    if skip_ref:
        query = query.where(
            (WaMessage.provider_ref.is_(None)) | (WaMessage.provider_ref != skip_ref)
        )
    rows = await session.scalars(query.order_by(WaMessage.created_at.desc()).limit(8))
    return list(reversed(list(rows)))


async def used_today(session: AsyncSession, phone: str) -> int:
    since = utcnow() - datetime.timedelta(days=1)
    return await session.scalar(
        select(func.count()).where(
            WaMessage.phone == phone,
            WaMessage.direction == "in",
            WaMessage.outcome == "discuss",
            WaMessage.created_at >= since,
        )
    )


def _needs_reminder(history: list[WaMessage], code: str) -> bool:
    recent = [m for m in history if m.direction == "out"][-REMIND_AFTER:]
    return not any(f"#SETUJU-{code}" in m.body or "menunggu keputusan" in m.body for m in recent)


async def answer(
    session: AsyncSession,
    request: WaRequest,
    text: str,
    phone: str,
    skip_ref: str | None,
    llm: LlmProvider | None = None,
) -> str | None:
    """Balasan role untuk pesan diskusi, atau None bila tidak bisa (pemanggil memakai templat)."""
    approval = await session.get(Approval, request.approval_id)
    step = await session.get(TaskStep, approval.step_id) if approval and approval.step_id else None
    task = await session.get(Task, request.task_id)
    agent = await session.get(Agent, step.agent_id) if step and step.agent_id else None
    if task is None or agent is None:
        return None
    if await used_today(session, phone) >= DAILY_LIMIT:
        return (
            f"*{agent.name}:* Maaf, diskusi lewat WhatsApp hari ini sudah mencapai batas. Kita "
            "lanjutkan besok, atau buka tugasnya di aplikasi. Keputusan tetap bisa dikirim kapan "
            "saja."
        )

    history = await _history(session, phone, skip_ref)
    system = SYSTEM.format(
        name=agent.name,
        title=agent.title,
        goal=agent.goal or "-",
        instructions=(agent.instructions or "-")[:1500],
    )
    prompt = "\n".join(
        [
            f"Pekerjaan {request.code}: {task.title} (versi {request.version})",
            f"Arahan tugas: {(task.brief or '-')[:1000]}",
            f"Yang ditanyakan sistem kepada pemilik: {request.shown.get('question', '-')}",
            "Status pekerjaan ini: "
            + ("menunggu keputusan pemilik" if request.status == "open" else "sudah diputuskan"),
            await kabar.progress(session, task),
            "Kabar dari MBUTI: saat tugas selesai atau berhenti sendiri, pemilik yang menerima "
            "permintaan persetujuan lewat WhatsApp diberi kabar; hasilnya dikirim bila diminta "
            '("kirim hasilnya", juga sebagai PDF atau Word).',
            "",
            "Hasil kerja Anda:",
            tampilan.tidy(step.output or "")[:3000] or "(tidak ada teks)",
            "",
            await _facts(session, agent, task),
            "",
            "Percakapan terakhir (lama ke baru):",
            *[f"{'MBUTI' if m.direction == 'out' else 'Pemilik'}: {m.body[:300]}" for m in history],
            "",
            f"Pesan pemilik sekarang:\n{text[:1000]}",
        ]
    )
    llm = llm or get_llm_provider()
    model = pahami.model()
    started = time.monotonic()
    try:
        generation = await asyncio.wait_for(
            llm.generate(model, system, prompt, SCHEMA), TIMEOUT_SECONDS
        )
    except (ModelUnavailable, ModelFailed, TimeoutError) as exc:
        logger.warning("Role tidak bisa menjawab diskusi WhatsApp: %s", exc)
        return None
    session.add(
        LlmCall(
            organization_id=agent.organization_id,
            agent_id=agent.id,
            kind=KIND,
            provider=llm.name,
            model=model,
            input_tokens=generation.input_tokens,
            output_tokens=generation.output_tokens,
            cost=cost_in_rupiah(model, generation.input_tokens, generation.output_tokens),
            latency_ms=int((time.monotonic() - started) * 1000),
            status="ok",
        )
    )
    reply = tampilan.tidy(str(generation.data.get("answer") or "").strip())[:1500]
    if not reply:
        return None
    needed = " ".join(str(generation.data.get("needed") or "").split())[:80]
    if needed:
        await _note_needed(session, agent, needed)
    lines = [f"*{agent.name}:* {reply}"]
    topic = " ".join(str(generation.data.get("make_skill") or "").split())[:500]
    if topic:
        lines.append(await _start_skill(session, agent, request, topic))
    if request.status == "open" and _needs_reminder(history, request.code):
        lines.append(
            f"\n_{request.code} masih menunggu keputusan Anda. Balas saja, mis. oke lanjut atau "
            "tolong perbaiki ..._"
        )
    return "\n".join(lines)


async def _start_skill(session: AsyncSession, agent: Agent, request: WaRequest, topic: str) -> str:
    """Usulan cara kerja baru dari diskusi; disusun worker, lalu dikirim untuk disepakati."""
    member = await session.get(Membership, request.member_id)
    number = await session.get(WaNumber, request.number_id) if request.number_id else None
    if member is None:
        return ""
    try:
        proposal = await usulan.start(session, agent, member, topic, number)
    except ConflictException as exc:
        return f"\n_Cara kerja baru belum bisa disusun: {exc.message}_"
    # Antrean dikirim sesudah commit oleh `masuk.handle`
    session.info["skill_enqueue"] = proposal.id
    return (
        f"\n_Saya susun dulu cara kerjanya ({proposal.code}). Nanti saya kirim untuk Anda periksa; "
        "baru disimpan bila Anda setuju._"
    )


async def _note_needed(session: AsyncSession, agent: Agent, needed: str) -> None:
    """Kemampuan yang tidak dimiliki siapa pun dicatat sekali per role untuk pengelola platform."""
    mapped = map_tool(needed)
    if mapped["support"] == "supported":
        # Tersedia di MBUTI, hanya belum dipasang: cukup disarankan, bukan permintaan alat baru
        return
    exists = await session.scalar(
        select(ToolRequest.id).where(
            ToolRequest.agent_id == agent.id,
            ToolRequest.requested == mapped["requested"],
            ToolRequest.status == "open",
        )
    )
    if not exists:
        session.add(
            ToolRequest(
                organization_id=agent.organization_id,
                agent_id=agent.id,
                revision_id=agent.active_revision_id,
                skill_name="Diminta lewat diskusi WhatsApp",
                requested=mapped["requested"],
            )
        )
