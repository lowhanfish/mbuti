"""
Pemilik meminta hasil pekerjaan dikirim lewat WhatsApp untuk dibaca sebelum memutuskan
("#LIHAT-K003", "kirimkan hasilnya"). Aturannya:

- Hanya ke nomor yang menerima permintaan persetujuan itu, dan hanya bila diminta; hasil tidak
  pernah ikut terkirim sendiri.
- Yang dikirim: teks hasil langkah yang dimintakan persetujuan, lalu berkas hasilnya (PDF, Word,
  Excel) bila ada dan kanalnya mampu.
- Bawaannya teks, karena itu keluaran role. Bila pemilik meminta bentuk lain ("konversi ke pdf",
  "kirim versi word"), berkas itu yang dikirim. Bila role belum membuatnya, teks itu dicatat sebagai
  laporan (`letters.report`), sehingga keterampilan dokumen yang sudah ada yang membuat Word dan
  PDF-nya (kop, gambar halaman) dan berkasnya ikut tampil di aplikasi; worker membuatnya lalu
  mengirimnya. Excel hanya dikirim bila role sudah membuatnya dari data.
- Permintaan lihat tidak pernah dianggap keputusan; pekerjaan tetap menunggu.
- Setiap pengiriman dicatat di catatan unduhan, seperti unduhan dari aplikasi.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Agent,
    Approval,
    DownloadLog,
    Membership,
    ResultDocument,
    Task,
    TaskAttachment,
    TaskStep,
    User,
    WaNumber,
    WaRequest,
)
from app.services.knowledge import storage
from app.services.letters import excel, report
from app.services.wa import diskusi, outbox, permintaan, tampilan
from app.services.wa.channel import get_channel

# Batas teks dalam satu pesan; selebihnya dibaca di aplikasi
MAX_TEXT = 3000
MEDIA = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
FORMAT_NAME = {"pdf": "PDF", "docx": "Word", "xlsx": "Excel"}


def _file_name(title: str, kind: str) -> str:
    name = " ".join("".join(c if c.isalnum() or c in " -_" else " " for c in title).split())
    return f"{(name or 'berkas')[:80]}.{kind}"


def _files(document: ResultDocument) -> list[tuple[str, str]]:
    """(jalur, jenis) yang dikirim: PDF bila ada, bila tidak Word; Excel selalu."""
    files = []
    if document.pdf_path:
        files.append((document.pdf_path, "pdf"))
    elif document.docx_path:
        files.append((document.docx_path, "docx"))
    if document.xlsx_path:
        files.append((document.xlsx_path, "xlsx"))
    return files


async def _report_for_text(
    session: AsyncSession, task: Task, step: TaskStep, documents: list[ResultDocument], output: str
) -> ResultDocument | None:
    """
    Laporan yang menampung teks hasil, agar keterampilan dokumen yang membuat berkasnya. Dipakai
    ulang bila sudah ada dan belum dibuat; laporan milik role sendiri tidak pernah ditimpa.
    """
    pending = next((d for d in documents if d.kind == report.KIND and d.needs_render), None)
    if pending or any(d.kind == report.KIND for d in documents):
        return pending
    content = report.clean_report(
        {"report_type": "Hasil", "title": task.title, "blocks": tampilan.blocks(output)}
    )
    if content is None:
        return None
    await report.record(session, task, step, content)
    return await session.scalar(
        select(ResultDocument).where(
            ResultDocument.task_id == task.id,
            ResultDocument.agent_id == step.agent_id,
            ResultDocument.kind == report.KIND,
        )
    )


async def send_result(
    session: AsyncSession,
    number: WaNumber,
    member: Membership,
    request: WaRequest,
    label: str,
    wanted: str | None = None,
) -> tuple[str, str]:
    """
    Mengantrekan hasil; mengembalikan (teks balasan, outcome). `wanted` (pdf, docx, xlsx) berarti
    pemilik meminta hasilnya dalam bentuk berkas itu; tanpa itu yang dikirim teksnya.
    """
    if request.number_id != number.id:
        return (
            f"Hasil {request.code} hanya dikirim ke nomor yang menerima permintaan persetujuannya.",
            "refused",
        )
    approval = await session.get(Approval, request.approval_id)
    step = await session.get(TaskStep, approval.step_id) if approval and approval.step_id else None
    task = await session.get(Task, request.task_id)
    if step is None or task is None:
        return f"Hasil {request.code} tidak ditemukan. Buka di aplikasi.", "refused"
    if permintaan.is_access(approval) and not (step.output or "").strip():
        # Belum ada hasil: yang ditunggu hanya izin membuka akun. Sesudah tugasnya selesai,
        # permintaan izin yang sama menjadi pintu ke hasilnya (pemberitahuan "Tugas selesai"
        # tidak punya permintaan sendiri).
        return (
            f"{request.code} bukan hasil, melainkan permintaan izin.\n"
            f"{permintaan.brief_line(task)}\n{approval.question}\n"
            f"Balas *ya* untuk mengizinkan atau *tidak* untuk menolak.",
            "view",
        )
    if permintaan.is_press(approval) and not (step.output or "").strip():
        return (
            f"{request.code} belum punya hasil. Kiken meminta izin menekan sebuah tombol di "
            "aplikasi; tombolnya bisa dilihat di halaman persetujuan. Balas *ya* untuk "
            "mengizinkan atau *tidak* untuk menolak.",
            "view",
        )
    # Pada pemeriksaan, yang diputuskan pemilik adalah hasil yang diperiksa; catatan pemeriksa
    # hanya menyertainya
    review_note, checker = "", ""
    author = await permintaan.author_label(session, step)
    if step.kind == "review" and step.parent_step_id:
        made_step = await session.get(TaskStep, step.parent_step_id)
        if made_step is not None and (made_step.output or "").strip():
            review_note = (step.output or "").strip()
            reviewer = await session.get(Agent, step.agent_id) if step.agent_id else None
            checker = reviewer.name if reviewer else "pemeriksa"
            step = made_step
    documents = list(
        await session.scalars(
            select(ResultDocument)
            .where(ResultDocument.task_id == task.id, ResultDocument.agent_id == step.agent_id)
            .order_by(ResultDocument.created_at)
        )
    )
    can_send_files = get_channel().files
    user = await session.get(User, member.user_id)
    name = user.full_name if user else ""

    def log(object_id, file_name: str) -> None:
        session.add(
            DownloadLog(
                organization_id=member.organization_id,
                member_id=member.id,
                member_name=name[:120],
                kind="hasil",
                object_id=str(object_id)[:60],
                file_name=f"{file_name} (lewat WhatsApp)"[:200],
                task_id=task.id,
            )
        )

    def send(document: ResultDocument, kind: str, file: dict) -> None:
        file_name = _file_name(f"{document.title or task.title} {request.code}", kind)
        # Berkas menyusul sesudah teks pengantarnya ("Berkasnya dikirim menyusul")
        outbox.later(
            session,
            organization_id=member.organization_id,
            phone=number.phone,
            body=f"{FORMAT_NAME[kind]} {request.code}: {file_name}",
            request_id=request.id,
            attachment={**file, "file_name": file_name, "media": MEDIA[kind]},
        )
        log(document.id, file_name)

    output = (step.output or "").strip()
    heading = f"{task.title[:80]} (versi {request.version})"
    decide = (
        [
            "Setelah membaca, balas saja dengan kalimat biasa, mis. _oke lanjut_ atau "
            "_tolong perbaiki ..._. Bisa juga:",
            tampilan.choices(request.code),
        ]
        if request.status == "open"
        else []
    )

    if wanted:
        label_kind = FORMAT_NAME[wanted]
        if not can_send_files:
            return (
                f"Kanal WhatsApp ini tidak bisa mengirim berkas. Hasil {request.code} bisa "
                "diunduh di aplikasi, atau minta versi teksnya.",
                "refused",
            )
        ready = [(d, path) for d in documents if (path := getattr(d, f"{wanted}_path"))]
        for document, path in ready:
            send(document, wanted, {"path": path})
        if not ready:
            if wanted == "xlsx" and (tables := excel.tables_from_text(output)):
                # Tabel pada teks hasil langsung dijadikan Excel
                file_name = _file_name(f"{task.title} {request.code}", "xlsx")
                path = storage.save(
                    member.organization_id, "xlsx", excel.workbook(task.title[:60], tables)
                )
                outbox.later(
                    session,
                    organization_id=member.organization_id,
                    phone=number.phone,
                    body=f"{FORMAT_NAME['xlsx']} {request.code}: {file_name}",
                    request_id=request.id,
                    attachment={"path": path, "file_name": file_name, "media": MEDIA["xlsx"]},
                )
                log(step.id, file_name)
                lines = [f"*Excel {request.code}*", heading, "Berkasnya dikirim menyusul.", ""]
                return "\n".join([*lines, *decide]).strip(), "view"
            if wanted == "xlsx":
                # Keterampilan spreadsheet menyusun dari data lampiran, bukan dari teks
                return (
                    f"Hasil {request.code} berupa teks, dan Excel hanya dibuat role dari data "
                    "lampiran. Bisa saya kirim sebagai PDF atau Word; balas mis. _kirim pdf-nya_.",
                    "view",
                )
            document = await _report_for_text(session, task, step, documents, output)
            if document is None:
                return (
                    f"{label_kind} untuk {request.code} belum bisa dibuat. Buka di aplikasi.",
                    "refused",
                )
            send(document, wanted, {"document_id": str(document.id), "kind": wanted})
        lines = [f"*{label_kind} {request.code}*", heading, "Berkasnya dikirim menyusul.", ""]
        return "\n".join([*lines, *decide]).strip(), "view"

    log(step.id, f"Teks hasil {request.code}")
    files = [(d, path, kind) for d in documents for path, kind in _files(d)]
    # Berkas buatan role di ruang kerjanya (video, gambar, dan sebagainya)
    made = list(
        await session.scalars(
            select(TaskAttachment)
            .where(TaskAttachment.task_id == task.id, TaskAttachment.source == "hasil")
            .order_by(TaskAttachment.created_at)
        )
    )
    if can_send_files:
        for document, path, kind in files:
            send(document, kind, {"path": path})
        for item in made:
            outbox.later(
                session,
                organization_id=member.organization_id,
                phone=number.phone,
                body=f"Berkas {request.code}: {item.file_name}",
                request_id=request.id,
                attachment={
                    "path": item.storage_path,
                    "file_name": item.file_name,
                    "media": item.mime_type,
                },
            )
            log(item.id, item.file_name)
    files = [*files, *((None, item.storage_path, "hasil") for item in made)]
    # Potongan layar yang dibaca program tidak ikut ke WhatsApp bila role sudah menjawab
    answer, mark, _ = output.partition(diskusi.READ_MARK)
    tidy = tampilan.tidy(answer if answer.strip() else output)
    if mark and answer.strip():
        tidy += "\n\n_Rincian yang dibaca dari layar ada di aplikasi._"
    body = tidy[:MAX_TEXT] or "(Langkah ini tidak menghasilkan teks.)"
    note = f"*Catatan {checker}:*\n{tampilan.tidy(review_note)[:600]}" if review_note else None
    lines = [
        f"*Hasil {request.code}*",
        heading,
        f"Dari: {author}" if author else None,
        "",
        body,
        "_…terpotong, selengkapnya di aplikasi_" if len(tidy) > MAX_TEXT else None,
        "",
        note,
        "" if note else None,
    ]
    if files and can_send_files:
        lines += [f"{len(files)} berkas dikirim menyusul.", ""]
    elif files:
        lines += ["Berkasnya hanya bisa diunduh di aplikasi pada kanal ini.", ""]
    lines += decide
    return "\n".join(line for line in lines if line is not None).strip(), "view"
