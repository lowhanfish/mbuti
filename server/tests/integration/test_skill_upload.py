"""Skill unggahan untuk role (PLANNING 0.19): diunggah, ditinjau, disetujui, lalu dibaca."""

# ruff: noqa: F811  (fixture `office` diimpor dari test_tasks)

import pytest

from app.core.exceptions import UnprocessableEntityException
from app.services.formation import unggahan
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
