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


async def test_command_needs_confidence_and_roles_are_listed():
    data = {
        "intent": "command",
        "code": "",
        "note": "",
        "confidence": 0.9,
        "action": "rahasia",
        "role": "Rani",
        "title": "Caption acara",
        "brief": "Buatkan caption.",
        "app": "",
    }
    llm = Scripted(data)
    intent = await pahami.understand("Rani buatkan caption", JOBS, [], None, llm, roles=["Rani"])
    # Tindakan yang tidak dikenal menjadi tugas biasa
    assert intent.kind == "command" and intent.command["action"] == "task"
    assert "Role yang bisa diberi permintaan: Rani" in llm.prompts[0]
    unsure = await pahami.understand("Rani?", JOBS, [], None, Scripted({**data, "confidence": 0.5}))
    assert unsure.kind == "unknown"


def test_prompt_lists_role_titles_so_the_model_can_pick_a_fitting_role():
    text = pahami._prompt("yang cocok saja", [], [], None, ["Kyo", "Piongnan"], {"Kyo": "Penulis"})
    assert "Jabatan tiap role: Kyo = Penulis" in text


async def test_a_full_model_hands_over_to_the_next_one(monkeypatch):
    monkeypatch.setattr(pahami.settings, "LLM_PROVIDER", "gemini")

    class FirstFull(Scripted):
        async def generate(self, model, system, user, schema, images=()):
            self.prompts.append(model)
            if model == pahami.settings.LLM_MODEL_FAST:
                raise ModelUnavailable("503")
            return Generation(self.data, 10, 10)

    llm = FirstFull({"intent": "question", "code": "", "note": "", "confidence": 0.9})
    intent = await pahami.understand("mantaap", JOBS, [], None, llm)
    assert intent is not None and intent.kind != "unknown"
    assert llm.prompts == [pahami.settings.LLM_MODEL_FAST, pahami.settings.LLM_MODEL_BALANCED]
