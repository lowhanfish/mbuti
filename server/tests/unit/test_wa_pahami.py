"""Pesan bebas dipahami model; persetujuan hanya bila yakin; model gagal berarti aturan."""

from app.services.llm.generation import Generation, ModelUnavailable
from app.services.wa import pahami

JOBS = [
    pahami.Job("K003", "Caption Instagram", "Kyo", 'Boleh lanjut "Periksa merek" ke Koko?'),
    pahami.Job("K004", "Caption Instagram", "Kyo", 'Boleh lanjut "Periksa klaim" ke Wekowa?'),
]


class Scripted:
    name = "scripted"

    def __init__(self, data=None, error=None):
        self.data, self.error, self.prompts = data, error, []

    async def generate(self, model, system, user, schema, images=()):
        self.prompts.append(user)
        if self.error:
            raise self.error
        return Generation(self.data, 10, 10)


async def test_free_text_view_request_with_job_named_by_role():
    llm = Scripted({"intent": "view", "code": "K004", "note": "", "confidence": 0.9})
    intent = await pahami.understand("kirim dong yang ke Wekowa", JOBS, [], None, llm)
    assert (intent.kind, intent.code) == ("view", "K004")
    # Model diberi daftar pekerjaan beserta role dan pertanyaannya
    assert (
        "K004: Caption Instagram | dari role Kyo" in llm.prompts[0] and "Wekowa" in llm.prompts[0]
    )


async def test_model_names_the_file_form_wanted():
    data = {"intent": "view", "code": "", "note": "", "format": "docx", "confidence": 0.9}
    intent = await pahami.understand("konversi ke word ya", JOBS, [], None, Scripted(data))
    assert (intent.kind, intent.wanted) == ("view", "docx")
    data["format"] = "text"
    assert (await pahami.understand("coba lihat", JOBS, [], None, Scripted(data))).wanted is None


async def test_approval_needs_confidence():
    sure = {"intent": "approve", "code": "K003", "note": "", "confidence": 0.95}
    unsure = {**sure, "confidence": 0.6}
    assert (await pahami.understand("oke lanjut", JOBS, [], None, Scripted(sure))).decision == (
        "approved"
    )
    assert (await pahami.understand("oke lanjut", JOBS, [], None, Scripted(unsure))).kind == (
        "unknown"
    )


def test_codes_outside_the_list_are_dropped_and_notes_kept():
    intent = pahami.to_intent(
        {"intent": "revise", "code": "K999", "note": "tambah tagar", "confidence": 0.9}, JOBS
    )
    assert (intent.kind, intent.decision, intent.code, intent.note) == (
        "decision",
        "revise",
        None,
        "tambah tagar",
    )
    # Pertanyaan diserahkan ke role untuk dijawab (diskusi), tidak pernah keputusan
    question = {"intent": "question", "code": "", "note": "", "confidence": 1}
    assert pahami.to_intent(question, JOBS).kind == "discuss"
    unclear = {**question, "intent": "unclear"}
    assert pahami.to_intent(unclear, JOBS).kind == "unknown"


async def test_model_failure_falls_back_to_rules():
    failing = Scripted(error=ModelUnavailable("kuota habis"))
    assert await pahami.understand("coba lihat K004", JOBS, [], None, failing) is None
    assert await pahami.understand("hai", JOBS, [], None, Scripted({"status": "done"})) is None


async def test_a_new_request_is_told_apart_from_a_decision():
    data = {"intent": "request", "code": "", "note": "", "confidence": 0.5}
    intent = await pahami.understand("buatkan caption", JOBS, [], None, Scripted(data))
    assert intent.kind == "request"


LABELS = {
    1: "Hanya pencarian atau cetak",
    2: "Mengubah data: minta persetujuan",
    3: "Jangan ditekan",
}


async def test_free_reply_picks_the_choice_it_means():
    llm = Scripted({"pilihan": 1, "confidence": 0.95})
    reply = '1. Tombol "Kembali" hanya untuk pindah halaman'
    assert await pahami.pick(reply, "Apa fungsinya?", LABELS, llm) == 1
    assert "Hanya pencarian atau cetak" in llm.prompts[0]


async def test_unsure_or_unknown_choice_is_not_taken():
    for data in (
        {"pilihan": 1, "confidence": 0.5},
        {"pilihan": 0, "confidence": 0.9},
        {"pilihan": 7, "confidence": 0.9},
        {"pilihan": "x", "confidence": 0.9},
    ):
        assert await pahami.pick("mungkin", "Apa fungsinya?", LABELS, Scripted(data)) is None


async def test_model_failure_leaves_the_choice_to_the_owner():
    llm = Scripted(error=ModelUnavailable("penuh"))
    assert await pahami.pick("yang pertama", "Apa fungsinya?", LABELS, llm) is None
