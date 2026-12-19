"""Skill unggahan untuk role (PLANNING 0.19): diunggah, ditinjau, disetujui, lalu dibaca."""

# ruff: noqa: F811  (fixture `office` diimpor dari test_tasks)

import base64
import uuid

import pytest

from app.core.exceptions import UnprocessableEntityException
from app.models import UploadedSkill
from app.services.formation import unggahan
from app.services.manager import chat
from app.services.wa.channel import GatewayChannel
from tests.integration.tasks import ScriptedLlm, create_task, run, work
from tests.integration.test_tasks import office  # noqa: F401

SKILL = """---
name: Isi E-Kinerja
description: Cara mengisi kegiatan harian.
---
Buka menu Kinerja Harian, lalu pilih periode bulan berjalan.
"""


@pytest.mark.parametrize(
    "line",
    ["password: rahasia123", "NIP 199001012020121001", "Kunci JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"],
)
def test_a_file_with_a_secret_is_refused(line):
    with pytest.raises(UnprocessableEntityException):
        unggahan.parse("a.md", f"# Cara\n{line}\n")


def test_talking_about_a_password_is_not_a_secret():
    data = unggahan.parse("a.md", "# Masuk\nPassword diambil dari brankas, jangan ditulis.")
    assert data["name"] == "Masuk"


async def test_a_skill_is_used_only_after_it_is_approved(database, office):
    admin = office["client"]
    base = f"/api/v1/admin/role/{office['rani']}/skill"
    body = {"filename": "ekinerja.md", "content": SKILL}
    (first, second) = [await admin.post(base, json=body) for _ in range(2)]
    assert first.status_code == 201 and second.status_code == 201, second.text
    (draft,) = (await admin.get(base)).json()["data"]
    assert draft["status"] == "draft" and draft["name"] == "Isi E-Kinerja"

    async def prompt() -> str:
        llm = ScriptedLlm(work("Selesai [1]."))
        task_id = await create_task(admin, office["rani"])
        await run(database, task_id, llm)
        return str(llm.calls)

    assert "Kinerja Harian" not in await prompt()
    response = await admin.post(f"{base}/{draft['id']}/setujui")
    assert response.status_code == 200, response.text
    assert "Kinerja Harian" in await prompt()
    assert (await admin.delete(f"{base}/{draft['id']}")).status_code == 200
    assert (await admin.get(base)).json()["data"] == []


async def test_an_organisation_skill_is_managed_by_admins_only(database, office, sign_in):
    admin = office["client"]
    body = {
        "filename": "ekinerja.md",
        "content": SKILL,
        "app_url": "https://kinerja.contoh.test/masuk",
    }
    assert (
        await (await sign_in("a_member")).post("/api/v1/admin/skill", json=body)
    ).status_code == 403
    admin = await sign_in("a_owner")
    response = await admin.post("/api/v1/admin/skill", json=body)
    assert response.status_code == 201, response.text
    skill = response.json()["data"]
    assert skill["app_origin"] == "https://kinerja.contoh.test"
    # Bukan milik role mana pun
    assert (await admin.get(f"/api/v1/admin/role/{office['rani']}/skill")).json()["data"] == []

    async def used(origin: str) -> list:
        async with database() as session:
            row = await session.get(UploadedSkill, uuid.UUID(skill["id"]))
            return await unggahan.for_apps(session, row.organization_id, frozenset({origin}))

    assert await used("https://kinerja.contoh.test") == []
    assert (await admin.post(f"/api/v1/admin/skill/{skill['id']}/setujui")).status_code == 200
    assert [n for n, _ in await used("https://kinerja.contoh.test")] == ["Isi E-Kinerja"]
    assert await used("https://lain.contoh.test") == []
    assert (await admin.delete(f"/api/v1/admin/skill/{skill['id']}")).status_code == 200


def test_the_role_skill_wins_over_the_organisation_skill():
    text = unggahan.for_work([("Umum", "a")], [("Saya", "b")])
    assert text.index("Umum") < text.index("Saya") and "ikuti yang ini" in text


async def test_the_manager_proposes_a_role_and_installs_on_approval(database, office, monkeypatch):
    admin = office["client"]
    llm = ScriptedLlm({"role": "Rani", "reason": "Cocok dengan tugasnya."})
    monkeypatch.setattr(chat, "get_llm_provider", lambda: llm)
    body = {"filename": "ekinerja.md", "content": SKILL}
    response = await admin.post("/api/v1/admin/manajer/skill", json=body)
    assert response.status_code == 200, response.text
    message = response.json()["data"][-1]
    assert message["proposal"]["kind"] == "skill" and message["proposal"]["status"] == "pending"
    base = f"/api/v1/admin/role/{office['rani']}/skill"
    assert (await admin.get(base)).json()["data"][0]["status"] == "draft"
    response = await admin.post(f"/api/v1/admin/manajer/usulan/{message['id']}/setujui")
    assert response.status_code == 200, response.text
    assert (await admin.get(base)).json()["data"][0]["status"] == "active"


def test_the_gateway_document_reaches_the_backend_as_text():
    payload = {
        "from": "6281234567890",
        "text": "untuk Rani",
        "media": {
            "kind": "document",
            "name": "a.md",
            "data": base64.b64encode(SKILL.encode()).decode(),
        },
    }
    (inbound,) = GatewayChannel.parse(None, payload)
    assert inbound.document == SKILL and inbound.file_name == "a.md"
