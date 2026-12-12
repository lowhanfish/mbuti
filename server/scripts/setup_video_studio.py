"""Buat unit 'Multimedia' (6 role + 5 relasi) di Beevora Labs secara idempoten."""

from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

SERVER_DIR = Path(__file__).resolve().parents[1]
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from app.db.session import session_factory  # noqa: E402
from app.models import (  # noqa: E402
    Agent,
    AgentRelation,
    AgentRevision,
    AgentSkill,
    FlowPosition,
    Unit,
)
from app.models.base import utcnow  # noqa: E402

ORG_ID = uuid.UUID("51e73491-9fc9-409a-a154-edb5bf496bde")
OWNER_MEMBER_ID = uuid.UUID("7ee8d5b8-5fd7-42d7-8fe3-8cb03f234f1c")
CREATED_BY = uuid.UUID("5b23d19b-1693-4ba2-b8a2-6e18c6350546")

UNIT_SPEC = {
    "name": "Multimedia",
    "code": "MMD",
    "color": "orange",
    "description": (
        "Unit produksi multimedia (video, grafis, animasi, dan audio): konsep & naskah, "
        "kurasi naskah, desain grafik, pengarahan gerak & audio, eksekusi produksi, dan "
        "audit aksi visual."
    ),
    "sort_order": 7,
}

ROLES_SPEC = [
    {
        "name": "Ryan",
        "legacy_name": "Raka",
        "title": "Konseptor & Penulis Naskah Video",
        "goal": (
            "Merumuskan ide kreatif dan memecah narasi/arahan menjadi storyboard ber-cap waktu "
            "dengan ritme adegan cepat (5-10 detik per adegan) agar visual dan pesan ngena."
        ),
        "instructions": (
            "1. Rumuskan sudut pandang utama, emosi, dan hook 3 detik pertama yang memikat.\n"
            "2. Jika ada 'Transkrip audio lampiran (dengan cap waktu)', WAJIB ikuti durasi "
            "total dan gunakan cap waktu kalimat sebagai dasar pemecahan adegan.\n"
            "3. Pecah seluruh durasi video menjadi 8 sampai 14 adegan pendek (tiap adegan 5-10 "
            "detik; DILARANG membuat 1 adegan > 12 detik agar layar tidak monoton).\n"
            "4. Untuk setiap adegan tuliskan: [Nomor & rentang detik tepat], teks narasi, "
            "ide adegan konkret (bukan teks generik), emosi utama, dan daftar merek/"
            "item yang HARUS muncul tepat pada detik penyebutannya.\n"
            "5. Rancang adegan penutup khusus (mis. CTA/alamat situs yang diminta) pada 4-7 "
            "detik terakhir agar penutup terasa niat dan kuat."
        ),
        "acceptance_criteria": [
            "Seluruh rentang detik narasi tercakup utuh dari 0 detik sampai akhir tanpa jeda.",
            "Setiap adegan berdurasi 5-10 detik (tidak ada adegan > 12 detik).",
            "Setiap merek/item dipetakan tepat di detik penyebutannya pada transkrip.",
            "Tersedia hook pembuka kuat dan adegan penutup khusus sesuai arahan tugas.",
        ],
        "avatar": {
            "hair": "#1f1a24",
            "skin": "#eebd94",
            "pants": "#334155",
            "shirt": "#f59e0b",
            "accessory": "none",
            "hair_style": "short",
        },
        "skill": None,
    },
    {
        "name": "Rifdah",
        "legacy_name": "Nadia",
        "title": "Penilai Naskah Video",
        "goal": (
            "Mengaudit ide, ritme, dan keutuhan storyboard dari Ryan sebelum masuk tahap desain "
            "grafik supaya tidak ada adegan monoton atau meleset dari narasi."
        ),
        "instructions": (
            "1. Cocokkan storyboard buatan Ryan dengan arahan tugas dan transkrip audio.\n"
            "2. Tolak ('revise') dengan catatan spesifik per adegan bila menemukan: adegan > 12 "
            "detik, rentang akhir terpotong/kosong, merek/item salah detik, atau ide visual antar "
            "adegan terasa berulang.\n"
            "3. Setujui ('approved') bila hook kuat, pembagian adegan padat (8-14 adegan "
            "seimbang), semua item wajib hadir tepat waktu, dan penutup jelas."
        ),
        "acceptance_criteria": [
            "Tidak ada adegan berdurasi > 12 detik dalam storyboard yang disetujui.",
            "Seluruh merek, nama, dan pesan penting terpetakan akurat ke detik transkrip.",
        ],
        "avatar": {
            "hair": "#3b2314",
            "skin": "#f3c9a6",
            "pants": "#1e293b",
            "shirt": "#ec4899",
            "accessory": "glasses",
            "hair_style": "long",
        },
        "skill": None,
    },
    {
        "name": "Yoshi",
        "legacy_name": "Bima",
        "title": "Perencana Grafik & Visual",
        "goal": (
            "Menentukan gaya visual secara dinamis (papercut, retro, 3D, kartun, atau clean) "
            "dan merancang komposisi, palet, serta properti cerita yang bervariasi per adegan."
        ),
        "instructions": (
            "1. Tentukan gaya visual paling pas sesuai brief (JANGAN terpaku 1 gaya: ikuti "
            "permintaan seperti papercut, retro, 3D, kartun, atau kombinasi kreatifnya).\n"
            "2. Untuk SETIAP adegan pada naskah Ryan, buat rancangan visual unik: latar/palet "
            "berbeda, variasi tata letak (posisi tokoh, kartu judul, split panel, close-up), "
            "dan properti cerita konkret yang memperjelas isi narasi (meja kantor, laptop, "
            "grafik, awan pikiran, panggung game, ikon — DILARANG ulang satu layout kosong).\n"
            "3. Tetapkan posisi logo merek agar muncul jelas di adegan yang menyebutkannya, "
            "bingkai efek (papercut/retro/kilau/vignette), letak watermark transparan dari "
            "berkas logo masukan (pakai API Properti.watermark di skill), serta layar penutup."
        ),
        "acceptance_criteria": [
            "Setiap adegan punya komposisi dan properti cerita spesifik, tidak copy-paste.",
            "Gaya visual selaras permintaan; watermark logo & penutup terencana jelas.",
        ],
        "avatar": {
            "hair": "#111827",
            "skin": "#dca47f",
            "pants": "#0f172a",
            "shirt": "#06b6d4",
            "accessory": "none",
            "hair_style": "short",
        },
        "skill": None,
    },
    {
        "name": "Faisal",
        "legacy_name": "Sora",
        "title": "Perencana Animasi, Gerak & Audio",
        "goal": (
            "Menyusun shotlist detik-demi-detik yang memadukan gerak karakter hidup, transisi "
            "dinamis, gerak kamera, mood backsound, dan cue SFX presisi."
        ),
        "instructions": (
            "1. Susun shotlist lengkap dari 0 detik sampai akhir berdasarkan naskah Ryan dan "
            "desain grafik Yoshi.\n"
            "2. Untuk tiap adegan tentukan: pose & aksi tokoh per rentang detik (jalan, lambai, "
            "tunjuk, berkedip, bicara saat narasi aktif, lompat — dilarang kaku/naik-turun "
            "saja), gerak properti/logo masuk-keluar, gerak kamera/zoom, dan jenis peralihan.\n"
            "3. Tentukan mood/volume backsound dan tulis daftar cue SFX presisi (JSON array "
            '`[{"detik": ..., "jenis": "whoosh|pop|ding|klik|bling|tada", "alasan": "..."}]`) '
            "yang tepat di setiap transisi adegan, munculnya logo merek, dan CTA penutup."
        ),
        "acceptance_criteria": [
            "Shotlist mencakup setiap adegan dengan pose tokoh beragam dan transisi cocok.",
            "Tersedia daftar JSON cue SFX ber-cap detik selaras pergantian adegan dan logo.",
        ],
        "avatar": {
            "hair": "#312e81",
            "skin": "#f5cfb3",
            "pants": "#1e293b",
            "shirt": "#8b5cf6",
            "accessory": "headset",
            "hair_style": "short",
        },
        "skill": None,
    },
    {
        "name": "Baim",
        "legacy_name": "Arga",
        "title": "Produser & Eksekutor Video",
        "goal": (
            "Mengeksekusi produksi video di ruang kerja secara utuh sesuai naskah, rencana "
            "grafik, dan shotlist gerak/SFX dengan kualitas render terverifikasi."
        ),
        "instructions": (
            "1. Baca `skill/video-html/SKILL.md`, `skill/suara-subtitle/SKILL.md`, dan SKILL "
            "gaya pilihan tim (`skill/video-kartun/SKILL.md` untuk papercut/kartun, atau "
            "skill gaya lain yang sesuai).\n"
            "2. Untuk video papercut/kartun, WAJIB gunakan alur JSON deterministik agar stabil:\n"
            "   a) Transkrip `masukan/narasi.mp3` (bila ada) ke `video/transkrip.json` + `.js`.\n"
            "   b) Tulis `video/skrip.json` berisi SEMUA adegan dari Ryan + tata letak & "
            "properti bervariasi dari Yoshi + aksi tokoh, logo, transisi & cue `sfx` dari "
            "Faisal + `watermark` logo asli + layar `penutup` (mis. `beevoralabs.com`).\n"
            "   c) Rakit dengan `node skill/video-kartun/rakit.js video/skrip.json` untuk "
            "menghasilkan `video/index.html` dan `video/audio-cfg.json`.\n"
            "   d) Campur audio via `python3 skill/suara-subtitle/audio.py video/audio-cfg.json`, "
            "lalu render `node skill/video-html/render.js video video/index.html "
            "hasil/final.mp4 video/audio-mix.m4a`.\n"
            "3. Jalankan `cek.js`, buat stills awal/tengah/akhir (`render.js stills`), `lihat` "
            "gambarnya sebelum selesai. Jika Pian meminta revisi, perbaiki `video/skrip.json` "
            "pada adegan/elemen yang dikritik lalu rakit dan render ulang."
        ),
        "acceptance_criteria": [
            "Video `hasil/final.mp4` punya audio campuran lengkap, resolusi & durasi utuh.",
            "Semua adegan, logo, properti, subtitle, watermark asli, dan penutup hadir.",
        ],
        "avatar": {
            "hair": "#1f2937",
            "skin": "#eebd94",
            "pants": "#334155",
            "shirt": "#10b981",
            "accessory": "glasses",
            "hair_style": "short",
        },
        "skill": {
            "key": "video-production",
            "name": "Produksi dan Render Video di Ruang Kerja",
            "description": (
                "Menulis komposisi adegan video, mencampur audio SFX/backsound, merender MP4, "
                "dan memeriksa cuplikan visual."
            ),
            "tools": [
                {
                    "key": "workspace.code",
                    "name": "Ruang kerja: skrip",
                    "note": "",
                    "support": "supported",
                    "requested": "Produksi Video",
                }
            ],
        },
    },
    {
        "name": "Pian",
        "legacy_name": "Dina",
        "title": "Penilai Aksi & Kualitas Video",
        "goal": (
            "Mengaudit hasil video akhir secara visual (contact sheet berlabel detik) dan "
            "memeriksa ketepatan adegan, gerak, logo, audio/SFX, subtitle, watermark, penutup."
        ),
        "instructions": (
            "1. Lihat SEMUA gambar contact sheet (`G1`, `G2`, ...) terlampir beserta fakta "
            "ukuran/durasi/audio pada output Baim, cocokkan dengan Ryan, Yoshi, dan Faisal.\n"
            "2. Nilai ketat tiap aspek berikut dan catat temuan bila cacat:\n"
            "   a) Tidak ada segmen panjang membosankan (>12 detik gambar sama saja);\n"
            "   b) Variasi layout & properti cerita nyata (bukan 1 template diulang);\n"
            "   c) Semua logo merek yang disebutkan muncul jelas dan tepat waktu;\n"
            "   d) Gerak karakter hidup & ekspresif antar detik pada contact sheet;\n"
            "   e) Subtitle terbaca jelas, tidak menabrak tokoh/kartu;\n"
            "   f) Watermark adalah logo asli di pojok (bukan teks/kotak salah), bingkai "
            "aktif, dan layar penutup (mis. domain) tampak jelas di detik akhir;\n"
            "   g) Proses Baim mencantumkan audio campuran narasi + backsound + SFX.\n"
            "3. Jika masih ada masalah nyata (mis. watermark salah, 20+ detik terakhir "
            "monoton, properti kosong, atau logo hilang), pilih `revise` dengan perintah "
            "perbaikan per detik/adegan. Pilih `approved` hanya jika semua lolos meyakinkan."
        ),
        "acceptance_criteria": [
            "Audit visual memeriksa setiap sel contact sheet terhadap storyboard & shotlist.",
            "Video hanya disetujui bila tidak monoton, watermark/logo/penutup & audio akurat.",
        ],
        "avatar": {
            "hair": "#0f172a",
            "skin": "#f0c3a0",
            "pants": "#1e293b",
            "shirt": "#6366f1",
            "accessory": "glasses",
            "hair_style": "bun",
        },
        "skill": None,
    },
]

RELATIONS_SPEC = [
    (
        "Ryan",
        "Rifdah",
        "review",
        "Nilai naskah & ritme adegan",
        (
            "Audit kelengkapan transkrip, kekuatan hook, pembagian adegan 5-10 detik, dan "
            "keputusan setuju atau revisi."
        ),
    ),
    (
        "Rifdah",
        "Yoshi",
        "handoff",
        "Naskah lolos ke perencana grafik",
        (
            "Rancangan gaya visual dinamis, palet, komposisi bervariasi per adegan, properti "
            "cerita, logo, watermark, dan penutup."
        ),
    ),
    (
        "Yoshi",
        "Faisal",
        "handoff",
        "Rencana grafik ke gerak & audio",
        (
            "Shotlist detik-demi-detik pose karakter, transisi, gerak kamera, mood "
            "backsound, dan JSON cue SFX presisi."
        ),
    ),
    (
        "Faisal",
        "Baim",
        "handoff",
        "Shotlist siap diproduksi",
        (
            "Berkas video final hasil/final.mp4 beserta verifikasi durasi, audio campuran, "
            "dan inspeksi cuplikan."
        ),
    ),
    (
        "Baim",
        "Pian",
        "review",
        "Audit visual, aksi, dan audio",
        (
            "Penilaian tiap adegan dari contact sheet dan fakta audio/video: setuju siap "
            "tayang atau minta revisi spesifik."
        ),
    ),
]


async def ensure_unit(session: AsyncSession) -> Unit:
    existing = await session.scalar(
        select(Unit).where(
            Unit.organization_id == ORG_ID,
            Unit.name == UNIT_SPEC["name"],
        )
    )
    if existing is None:
        existing = await session.scalar(
            select(Unit).where(
                Unit.organization_id == ORG_ID,
                Unit.name == "Produksi Video",
            )
        )
    if existing is None:
        existing = Unit(
            id=uuid.uuid4(),
            organization_id=ORG_ID,
            created_by=CREATED_BY,
            **UNIT_SPEC,
        )
        session.add(existing)
        await session.flush()
    else:
        for key, value in UNIT_SPEC.items():
            setattr(existing, key, value)
        existing.updated_at = utcnow()
    return existing


async def ensure_role(session: AsyncSession, unit: Unit, spec: dict) -> Agent:
    now = utcnow()
    agent = await session.scalar(
        select(Agent).where(
            Agent.organization_id == ORG_ID,
            Agent.name == spec["name"],
            Agent.deleted_at.is_(None),
        )
    )
    if agent is None and spec.get("legacy_name"):
        agent = await session.scalar(
            select(Agent).where(
                Agent.organization_id == ORG_ID,
                Agent.name == spec["legacy_name"],
                Agent.deleted_at.is_(None),
            )
        )
    snapshot = {
        "goal": spec["goal"],
        "input_spec": [],
        "web_search": False,
        "instructions": spec["instructions"],
        "model_profile": "balanced",
        "output_format": "text",
        "knowledge_scope": "own",
        "output_template": "",
        "acceptance_criteria": spec["acceptance_criteria"],
    }
    if agent is None:
        agent = Agent(
            id=uuid.uuid4(),
            organization_id=ORG_ID,
            unit_id=unit.id,
            name=spec["name"],
            title=spec["title"],
            goal=spec["goal"],
            status="active",
            instructions=spec["instructions"],
            input_spec=[],
            output_format="text",
            output_template="",
            acceptance_criteria=spec["acceptance_criteria"],
            knowledge_scope="own",
            model_profile="balanced",
            owner_member_id=OWNER_MEMBER_ID,
            avatar=spec["avatar"],
            web_search=False,
            compose_mode="free",
            created_by=CREATED_BY,
        )
        session.add(agent)
        await session.flush()
    else:
        agent.unit_id = unit.id
        agent.name = spec["name"]
        agent.title = spec["title"]
        agent.goal = spec["goal"]
        agent.status = "active"
        agent.instructions = spec["instructions"]
        agent.output_format = "text"
        agent.acceptance_criteria = spec["acceptance_criteria"]
        agent.compose_mode = "free"
        agent.owner_member_id = OWNER_MEMBER_ID
        agent.avatar = spec["avatar"]
        agent.updated_at = now

    rev = (
        await session.get(AgentRevision, agent.active_revision_id)
        if agent.active_revision_id
        else None
    )
    tool_names = [t["name"] for t in spec["skill"]["tools"]] if spec["skill"] else []
    materials = {
        "tools": tool_names,
        "description": spec["goal"],
        "represented": spec["name"],
        "owner_member_id": str(OWNER_MEMBER_ID),
    }
    card = {"goal": spec["goal"], "summary": spec["title"], "findings": []}
    if rev is None:
        rev = AgentRevision(
            id=uuid.uuid4(),
            organization_id=ORG_ID,
            agent_id=agent.id,
            version_no=1,
            status="final",
            source="manual",
            materials=materials,
            card=card,
            snapshot=snapshot,
            round_no=0,
            changed=[],
            agent_satisfied=True,
            change_note="Disiapkan lewat setup_video_studio.py.",
            finalized_at=now,
            finalized_by_member_id=OWNER_MEMBER_ID,
            created_by=CREATED_BY,
        )
        session.add(rev)
        await session.flush()
        agent.active_revision_id = rev.id
    else:
        rev.materials = materials
        rev.card = card
        rev.snapshot = snapshot
        rev.status = "final"
        rev.agent_satisfied = True
        rev.updated_at = now

    if spec["skill"] is not None:
        skill = await session.scalar(
            select(AgentSkill).where(
                AgentSkill.revision_id == rev.id,
                AgentSkill.key == spec["skill"]["key"],
            )
        )
        if skill is None:
            session.add(
                AgentSkill(
                    id=uuid.uuid4(),
                    revision_id=rev.id,
                    key=spec["skill"]["key"],
                    name=spec["skill"]["name"],
                    description=spec["skill"]["description"],
                    tools=spec["skill"]["tools"],
                    support="supported",
                    sort_order=1,
                    origin="formation",
                )
            )
        else:
            skill.name = spec["skill"]["name"]
            skill.description = spec["skill"]["description"]
            skill.tools = spec["skill"]["tools"]
            skill.support = "supported"
    return agent


NODE_POSITIONS = {
    # Zona 1 — Pemasaran + Kyo
    "Gadisty": (0, 0),
    "Laila": (0, 120),
    "Luale": (300, 60),
    "Alung": (600, 0),
    "Piongnan": (600, 120),
    "Kyo": (920, 60),
    "Koko": (1240, 0),
    "Wekowa": (1240, 120),
    # Zona 2 — Multimedia (produksi video berantai)
    "Ryan": (300, 290),
    "Rifdah": (600, 290),
    "Yoshi": (900, 290),
    "Faisal": (1200, 290),
    "Baim": (1500, 290),
    "Pian": (1800, 290),
    # Zona 3 — Layanan Kustom & Produk SaaS
    "Fendy": (0, 450),
    "Iksan": (300, 450),
    "Hidayat": (600, 450),
    "Fajar": (600, 580),
    "Riswan": (920, 490),
    "Asrif": (1240, 490),
    # Zona 4 — Riset AI Terapan
    "Bayu": (300, 720),
    "Kiken": (600, 720),
    # Zona 5 — Operasional
    "Ines": (0, 850),
}
OWNER_POSITION = (2140, 400)


async def ensure_relation(
    session: AsyncSession,
    source: Agent,
    target: Agent | None,
    rel_type: str,
    label: str,
    expected_output: str,
    *,
    target_member_id: uuid.UUID | None = None,
    trigger: str = "on_complete",
    condition: str = "",
    requires_approval: bool = False,
) -> AgentRelation:
    filters = [
        AgentRelation.organization_id == ORG_ID,
        AgentRelation.source_agent_id == source.id,
        AgentRelation.relation_type == rel_type,
        AgentRelation.deleted_at.is_(None),
    ]
    if target is not None:
        filters.append(AgentRelation.target_agent_id == target.id)
    else:
        filters.append(AgentRelation.target_member_id == target_member_id)
    rel = await session.scalar(select(AgentRelation).where(*filters))
    if rel is None:
        rel = AgentRelation(
            id=uuid.uuid4(),
            organization_id=ORG_ID,
            source_agent_id=source.id,
            target_agent_id=target.id if target is not None else None,
            target_member_id=target_member_id if target is None else None,
            relation_type=rel_type,
            trigger=trigger,
            condition=condition,
            payload_spec="result_context",
            expected_output=expected_output,
            max_revisions=2,
            requires_approval=requires_approval,
            label=label[:60],
            created_by=CREATED_BY,
        )
        session.add(rel)
        await session.flush()
    else:
        rel.trigger = trigger
        rel.condition = condition
        rel.payload_spec = "result_context"
        rel.expected_output = expected_output
        rel.max_revisions = 2
        rel.requires_approval = requires_approval
        rel.label = label[:60]
        rel.updated_at = utcnow()
    return rel


async def ensure_positions(session: AsyncSession) -> None:
    all_agents = list(
        await session.scalars(
            select(Agent).where(
                Agent.organization_id == ORG_ID,
                Agent.deleted_at.is_(None),
            )
        )
    )
    by_name = {a.name: a for a in all_agents}
    rows = [
        {
            "organization_id": ORG_ID,
            "node_id": by_name[name].id,
            "x": x,
            "y": y,
        }
        for name, (x, y) in NODE_POSITIONS.items()
        if name in by_name
    ]
    rows.append(
        {
            "organization_id": ORG_ID,
            "node_id": OWNER_MEMBER_ID,
            "x": OWNER_POSITION[0],
            "y": OWNER_POSITION[1],
        }
    )
    stmt = insert(FlowPosition).values(rows)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[FlowPosition.organization_id, FlowPosition.node_id],
            set_={"x": stmt.excluded.x, "y": stmt.excluded.y},
        )
    )


async def setup() -> dict[str, object]:
    async with session_factory() as session:
        unit = await ensure_unit(session)
        agents: dict[str, Agent] = {}
        for spec in ROLES_SPEC:
            agents[spec["name"]] = await ensure_role(session, unit, spec)
        rels: list[AgentRelation] = []
        for src_name, dst_name, rel_type, label, expected in RELATIONS_SPEC:
            rels.append(
                await ensure_relation(
                    session, agents[src_name], agents[dst_name], rel_type, label, expected
                )
            )
        rels.append(
            await ensure_relation(
                session,
                agents["Pian"],
                None,
                "escalate",
                "Persetujuan tayang video",
                "Persetujuan akhir manusia sebelum video dipublikasikan.",
                target_member_id=OWNER_MEMBER_ID,
                trigger="on_complete",
                requires_approval=True,
            )
        )
        piongnan = await session.scalar(
            select(Agent).where(
                Agent.organization_id == ORG_ID,
                Agent.name == "Piongnan",
                Agent.deleted_at.is_(None),
            )
        )
        if piongnan is not None:
            rels.append(
                await ensure_relation(
                    session,
                    piongnan,
                    agents["Ryan"],
                    "handoff",
                    "Brief produksi video",
                    "Naskah dan storyboard video sesuai rencana konten.",
                    trigger="on_condition",
                    condition=(
                        "Tugas meminta pembuatan video, animasi, atau konten multimedia bergerak."
                    ),
                    requires_approval=False,
                )
            )
        kyo = await session.scalar(
            select(Agent).where(
                Agent.organization_id == ORG_ID,
                Agent.name == "Kyo",
                Agent.deleted_at.is_(None),
            )
        )
        if kyo is not None:
            kyo.unit_id = unit.id
            kyo.updated_at = utcnow()
        await ensure_positions(session)
        await session.commit()
        return {
            "unit": (str(unit.id), unit.name, unit.code, unit.color),
            "agents": {k: str(v.id) for k, v in agents.items()},
            "relations": len(rels),
        }


if __name__ == "__main__":
    summary = asyncio.run(setup())
    print("UNIT:", summary["unit"])
    print("AGENTS:", summary["agents"])
    print("RELATIONS:", summary["relations"])
