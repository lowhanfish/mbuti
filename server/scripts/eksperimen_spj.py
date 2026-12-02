"""
Menjalankan eksperimen SPJ sintetis (PLANNING bagian 0.13) pada database uji sekali pakai.

Role pemeriksa dibentuk lewat alur pembentukan yang sudah ada, lalu tiap SPJ (PDF) dijalankan
sebagai tugas.
Model dan embedding mengikuti `LLM_PROVIDER` dan `EMBEDDING_PROVIDER` (gemini, local, atau mock).

    APP_ENV=testing TEST_DB_NAME=mbuti_spj_test python -m scripts.eksperimen_spj siapkan
    APP_ENV=testing TEST_DB_NAME=mbuti_spj_test python -m scripts.eksperimen_spj jalankan
    --keluaran ../eksperimen/spj/hasil/gemini.json
    APP_ENV=testing TEST_DB_NAME=mbuti_spj_test python -m scripts.eksperimen_spj hapus

Database uji dibuat di server yang sama dengan DATABASE_URL, dengan nama TEST_DB_NAME, dan dihapus
lagi di akhir.
"""

import argparse
import asyncio
import json
import os
import secrets
import sys
import time
import uuid
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import SERVER_DIR, settings
from app.core.security import hash_password
from app.db.engine import build_async_engine
from app.models import Membership, Organization, Unit, User
from app.models.base import utcnow
from app.services.engine.execution import Providers, advance
from app.services.formation.job import run_job
from app.services.knowledge.ingest import ingest_version
from app.services.llm.embedding import get_embedding_provider
from app.services.llm.generation import get_llm_provider
from app.workers.execution import execute_task
from app.workers.formation import run_formation
from app.workers.ingestion import process_version

EKSPERIMEN = SERVER_DIR.parent / "eksperimen" / "spj"
ROLE = "/api/v1/admin/role"
KNOWLEDGE = "/api/v1/admin/pengetahuan"
TASKS = "/api/v1/admin/tugas"
# Jawaban tetap atas pertanyaan pembentukan; tidak diubah antar-penyedia agar adil
BRIEF_1 = "Periksa SPJ terlampir sesuai Aturan Pemeriksaan SPJ Kegiatan dan tulis temuannya."
JAWABAN = (
    "Hasil dikirim ke PPK. Formatnya persis seperti pada uraian jabatan: daftar temuan "
    "bernomor, satu baris "
    "satu temuan. Tidak ada contoh lain; aturan pemeriksaan ada pada pengetahuan organisasi."
)


def _asal_dsn() -> str:
    from app.core.config import parse_database_url

    asal = parse_database_url(settings.DATABASE_URL.get_secret_value())
    return asal.set(drivername="postgresql").render_as_string(hide_password=False)


def _pastikan_uji() -> None:
    assert settings.APP_ENV == "testing", "Jalankan dengan APP_ENV=testing."
    assert settings.TEST_DB_NAME not in ("mbuti", "mbuti_test"), "Pakai nama database sekali pakai."


def siapkan() -> None:
    _pastikan_uji()
    nama = settings.TEST_DB_NAME
    with psycopg.connect(_asal_dsn(), autocommit=True) as conn:
        ada = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (nama,)).fetchone()
        if not ada:
            conn.execute(f'CREATE DATABASE "{nama}"')
    command.upgrade(Config(str(SERVER_DIR / "alembic.ini")), "head")
    print("Database uji siap.")


def hapus() -> None:
    _pastikan_uji()
    with psycopg.connect(_asal_dsn(), autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{settings.TEST_DB_NAME}" WITH (FORCE)')
    print("Database uji dihapus.")


async def _masuk(application, sessions) -> AsyncClient:
    password = secrets.token_urlsafe(16)
    async with sessions() as session:
        org = Organization(name="Dinas Fiktif Sumber Baru", slug=f"spj-{uuid.uuid4().hex[:8]}")
        user = User(
            email=f"pemilik-{uuid.uuid4().hex[:6]}@uji.test",
            full_name="Pemilik Uji",
            password_hash=hash_password(password),
            is_verified=True,
        )
        session.add_all([org, user])
        await session.flush()
        session.add(Unit(organization_id=org.id, name="Sekretariat", code="SEK"))
        session.add(
            Membership(
                organization_id=org.id,
                user_id=user.id,
                access_role="owner",
                status="active",
                joined_at=utcnow(),
            )
        )
        await session.commit()
        email = user.email
    client = AsyncClient(transport=ASGITransport(app=application), base_url="http://localhost:8000")
    response = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    client.headers["X-CSRF-Token"] = client.cookies["mbuti_csrf"]
    return client


async def jalankan(
    keluaran: Path, hanya: list[str], ulang: int, kunci_berkas: str, uraian_berkas: str, brief: str
) -> None:
    _pastikan_uji()
    from main import create_application

    antre: dict[str, list[str]] = {"ingest": [], "bentuk": [], "tugas": []}
    process_version.apply_async = lambda args, **_: antre["ingest"].append(args[0])  # type: ignore
    run_formation.apply_async = lambda args, **_: antre["bentuk"].append(args[0])  # type: ignore
    execute_task.apply_async = lambda args, **_: antre["tugas"].append(args[0])  # type: ignore
    settings.UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR_UJI", "/tmp/mbuti-uji-spj"))

    engine = build_async_engine(poolclass=NullPool)
    sessions = async_sessionmaker(bind=engine, expire_on_commit=False)
    llm, embedder = get_llm_provider(), get_embedding_provider()
    print(f"Penyedia model: {llm.name}; embedding: {type(embedder).__name__}")
    client = await _masuk(create_application(), sessions)

    async def olah():
        while antre["ingest"]:
            await ingest_version(sessions, uuid.UUID(antre["ingest"].pop(0)), embedder)

    async def putaran():
        while antre["bentuk"]:
            await run_job(sessions, uuid.UUID(antre["bentuk"].pop(0)), llm)

    # Pengetahuan: aturan pemeriksaan milik organisasi
    aturan = (EKSPERIMEN / "aturan_pemeriksaan.md").read_bytes()
    r = await client.post(
        f"{KNOWLEDGE}/create",
        data={"scope": "organization", "title": "Aturan Pemeriksaan SPJ Kegiatan"},
        files={"file": ("aturan_pemeriksaan.md", aturan, "text/markdown")},
    )
    assert r.status_code == 201, r.text
    await olah()

    # Pembentukan role lewat alur yang ada
    r = await client.post(
        f"{ROLE}/create",
        json={"name": "Sinta", "title": "Pemeriksa SPJ Kegiatan", "mode": "formation"},
    )
    assert r.status_code == 201, r.text
    role = r.json()["data"]
    uraian = (EKSPERIMEN / uraian_berkas).read_bytes()
    r = await client.post(
        f"{KNOWLEDGE}/create",
        data={"scope": "agent", "scope_id": role["id"], "doc_type": "uraian_jabatan"},
        files={"file": ("uraian_jabatan.md", uraian, "text/markdown")},
    )
    assert r.status_code == 201, r.text
    await olah()
    r = await client.put(
        f"{ROLE}/{role['id']}/pembentukan/bahan",
        json={
            "description": (
                "Memeriksa SPJ kegiatan sesuai Aturan Pemeriksaan SPJ Kegiatan dan menulis temuan."
            ),
            "tools": [],
            "represented": "PPK",
        },
    )
    assert r.status_code == 200, r.text
    r = await client.post(f"{ROLE}/{role['id']}/pembentukan/analisis", json={})
    assert r.status_code == 202, r.text
    await putaran()
    for _ in range(3):
        data = (await client.get(f"{ROLE}/{role['id']}/pembentukan")).json()["data"]
        buka = [m for m in data["messages"] if m["kind"] == "question" and m.get("required")]
        if data["status"] == "ready" or not buka:
            break
        r = await client.post(
            f"{ROLE}/{role['id']}/pembentukan/jawab",
            json={"answers": [{"question_id": q["id"], "text": JAWABAN} for q in buka]},
        )
        assert r.status_code == 202, r.text
        await putaran()
    r = await client.post(
        f"{ROLE}/{role['id']}/pembentukan/final",
        json={
            "change_note": "Versi eksperimen",
            "status_after": "active",
            "override_reason": "Eksperimen: pertanyaan sudah dijawab tetap.",
        },
    )
    assert r.status_code == 200, r.text
    await olah()
    detail = (await client.get(f"{ROLE}/{role['id']}")).json()["data"]
    print("Role aktif:", detail["name"], detail["status"], "versi", detail["active_version_no"])

    kunci = json.loads((EKSPERIMEN / kunci_berkas).read_text(encoding="utf-8"))
    hasil = json.loads(keluaran.read_text(encoding="utf-8")) if keluaran.exists() else {}
    catatan_path = keluaran.with_suffix(".catatan.json")
    catatan = json.loads(catatan_path.read_text(encoding="utf-8")) if catatan_path.exists() else {}
    keluaran.parent.mkdir(parents=True, exist_ok=True)
    catatan["role"] = {
        "instructions": detail.get("instructions"),
        "goal": detail.get("goal"),
        "output_format": detail.get("output_format"),
        "provider": llm.name,
    }

    for kode, isi in kunci.items():
        if hanya and kode not in hanya:
            continue
        if kode in hasil:
            continue
        pdf = (EKSPERIMEN / isi["berkas"]).read_bytes()
        for percobaan in range(1, ulang + 2):
            mulai = time.time()
            r = await client.post(
                f"{TASKS}/lampiran", files={"file": (f"{kode}.pdf", pdf, "application/pdf")}
            )
            assert r.status_code == 201, r.text
            lampiran = r.json()["data"]["id"]
            r = await client.post(
                f"{TASKS}/create",
                json={
                    "title": f"Periksa {kode}",
                    "brief": brief,
                    "entry_agent_id": role["id"],
                    "inputs": {
                        spec["key"]: "Periksa SPJ terlampir (PDF) sesuai aturan pemeriksaan."
                        for spec in detail["input_spec"]
                        if spec["type"] in ("short_text", "long_text")
                    },
                    "budget_limit": 100_000,
                    "attachment_ids": [lampiran],
                    "web_search": "off",
                },
            )
            assert r.status_code == 201, r.text
            task_id = r.json()["data"]["id"]
            antre["tugas"].clear()
            for _ in range(20):
                if not await advance(sessions, uuid.UUID(task_id), Providers(llm, embedder)):
                    break
            rincian = (await client.get(f"{TASKS}/{task_id}")).json()["data"]
            langkah = rincian["steps"]
            keluar = langkah[-1]["output"] if langkah else ""
            catatan[kode] = {
                "status_tugas": rincian["status"],
                "langkah": [
                    {
                        "status": s["status"],
                        "model": s["model"],
                        "tokens": s["tokens"],
                        "cost": s["cost"],
                        "sumber": len(s["citations"]),
                    }
                    for s in langkah
                ],
                "detik": round(time.time() - mulai, 1),
                "percobaan": percobaan,
            }
            if rincian["status"] == "completed" and keluar:
                hasil[kode] = keluar
                print(f"{kode}: selesai ({catatan[kode]['detik']} dtk)")
                break
            print(f"{kode}: gagal teknis ({rincian['status']}), percobaan {percobaan}")
            await asyncio.sleep(20)
        keluaran.write_text(
            json.dumps(hasil, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        catatan_path.write_text(
            json.dumps(catatan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        await asyncio.sleep(4)
    await client.aclose()
    await engine.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Eksperimen SPJ sintetis.")
    sub = parser.add_subparsers(dest="perintah", required=True)
    sub.add_parser("siapkan")
    sub.add_parser("hapus")
    j = sub.add_parser("jalankan")
    j.add_argument("--keluaran", type=Path, required=True)
    j.add_argument("--hanya", nargs="*", default=[])
    j.add_argument("--kunci", default="kunci_jawaban.json")
    j.add_argument("--uraian", default="uraian_jabatan.md")
    j.add_argument("--brief", default=BRIEF_1)
    j.add_argument("--ulang", type=int, default=2, help="percobaan ulang untuk kegagalan teknis")
    args = parser.parse_args(argv)
    if args.perintah == "siapkan":
        siapkan()
    elif args.perintah == "hapus":
        hapus()
    else:
        asyncio.run(
            jalankan(args.keluaran, args.hanya, args.ulang, args.kunci, args.uraian, args.brief)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
