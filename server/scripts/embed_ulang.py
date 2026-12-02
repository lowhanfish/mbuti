"""
Hitung ulang embedding seluruh potongan dokumen dengan penyedia embedding yang sedang dipakai.

Vektor dari penyedia atau model berbeda tidak sebanding, jadi setelah mengganti
`EMBEDDING_PROVIDER` (mis. dari gemini ke local) jalankan ini sebelum mencari atau menjalankan role:

    python -m scripts.embed_ulang
    python -m scripts.embed_ulang --organisasi slug-organisasi

Tidak ada dokumen yang dihapus atau diubah; hanya kolom vektornya yang dihitung ulang. Aman
diulang bila terhenti: potongan yang sudah dihitung ulang tidak dihitung lagi.
"""

import argparse
import asyncio
import sys

from sqlalchemy import select, update

from app.core.config import settings
from app.db.session import engine, session_factory
from app.models import Document, DocumentChunk, DocumentVersion, Organization
from app.services.knowledge.ingest import _embed_chunks
from app.services.llm.embedding import get_embedding_provider


async def run(slug: str | None) -> int:
    provider = get_embedding_provider()
    print(f"Penyedia embedding: {settings.EMBEDDING_PROVIDER}")
    async with session_factory() as session:
        query = (
            select(DocumentVersion.id, Document.id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(DocumentVersion.status == "ready")
        )
        if slug:
            query = query.join(Organization, Organization.id == Document.organization_id).where(
                Organization.slug == slug
            )
        versions = [row[0] for row in (await session.execute(query)).all()]
        if not versions:
            print("Tidak ada versi dokumen yang siap.")
            return 0
        await session.execute(
            update(DocumentChunk)
            .where(DocumentChunk.version_id.in_(versions))
            .values(embedding=None)
        )
        await session.commit()
    done = 0
    for version_id in versions:
        async with session_factory() as session:
            version = await session.get(DocumentVersion, version_id)
            document = await session.get(Document, version.document_id)
            await _embed_chunks(session, version, document, provider)
            await session.commit()
        done += 1
        print(f"  {done}/{len(versions)} versi selesai")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hitung ulang embedding dokumen.")
    parser.add_argument("--organisasi", help="slug organisasi; kosong berarti semua")
    args = parser.parse_args(argv)

    async def go() -> int:
        try:
            return await run(args.organisasi)
        finally:
            await engine.dispose()

    return asyncio.run(go())


if __name__ == "__main__":
    sys.exit(main())
