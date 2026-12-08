"""Kerja di aplikasi dalam tugas dan tugas rutin (kontrak API bagian 22)."""

import asyncio
import uuid
from types import SimpleNamespace

import pytest
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright
from sqlalchemy import select, update

from app.models import Agent, BrowserRun, VaultAccount
from app.services.browser import live, runner
from app.services.engine import app_work
from app.services.llm.embedding import MockEmbedding
from app.services.llm.generation import Generation
from app.services.schedule.runner import dispatch
from app.services.vault import secrets
from scripts.aplikasi_tiruan import PASSWORD, USERNAME, MockApp
from tests.browser.helpers import LOGIN, ScriptedModel
from tests.browser.test_live import SEARCH
from tests.integration.tasks import (
    ScriptedLlm,
    create_task,
    decide,
    detail,
    events,
    pending,
    run,
)
from tests.integration.test_schedule_runner import DATES, FIRST, MINUTE
from tests.integration.world import add_agents

ADMIN = "/api/v1/admin"


@pytest.fixture(autouse=True)
async def chromium_installed() -> None:
    async with async_playwright() as playwright:
        try:
            browser = await playwright.chromium.launch()
        except PlaywrightError:
            pytest.skip("Chromium belum dipasang")
        await browser.close()


@pytest.fixture
def app():
    with MockApp() as server:
        yield server


class BrowserLlm:
    """Model naskah untuk peramban, memakai bentuk penyedia model."""

    name = "fake"

    def __init__(self, *script):
        self.model = ScriptedModel(*script)

    async def generate(self, model, system, user, schema, **_):
        return Generation(await self.model(system, user, schema), 1000, 100)


async def prepare(
    world, app, *, password: str = PASSWORD, access: str = "auto", change: str = "ask"
) -> tuple[str, str]:
    """
    Role yang ditanggung `a_member` beserta satu akun brankas. Uji kerja di aplikasi memakai
    cara akses otomatis; "tanya dulu" diuji di test_vault_modes.py.
    """
    [agent] = await add_agents(world, "a", "Rani")
    async with world.sessions() as session:
        await session.execute(
            update(Agent)
            .where(Agent.id == uuid.UUID(agent))
            .values(owner_member_id=world.members["a_member"].id)
        )
        account = VaultAccount(
            id=uuid.uuid4(),
            organization_id=world.organizations["a"].id,
            agent_id=uuid.UUID(agent),
            name="Aplikasi Tiruan",
            responsible_member_id=world.members["a_member"].id,
            password_changed_at=world.members["a_member"].joined_at,
            access_mode=access,
            change_mode=change,
        )
        for column, value in (
            ("url", f"{app.url}/masuk"),
            ("other_urls", "[]"),
            ("username", USERNAME),
            ("password", password),
        ):
            secrets.seal(account, column, value)
        session.add(account)
        await session.commit()
    return agent, str(account.id)


async def browse(world, queued: list[str], llm) -> None:
    await runner.execute(world.sessions, queued.pop(0), lambda: llm, MockEmbedding)


async def start(world, sign_in, database, app, queued_runs, **changes):
    agent, account = await prepare(world, app)
    owner = await sign_in("a_member")
    task_id = await create_task(
        owner,
        agent,
        title="Profil Budi Teladan",
        brief="Carikan profil pegawai Budi Teladan.",
        app_account_id=account,
        **changes,
    )
    await run(database, task_id, ScriptedLlm())
    assert len(queued_runs) == 1
    return owner, agent, account, task_id


async def test_task_reads_the_app_and_hides_it_from_others(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    task = await detail(owner, task_id)
    assert task["status"] == "running" and task["app"]["run_status"] == "queued", task["events"]
    assert events(task, "app_started")
    # Menunggu aplikasi: mesin tugas tidak membuat putaran kedua
    await run(database, task_id, ScriptedLlm())
    assert len(queued_runs) == 1

    llm = BrowserLlm(
        *LOGIN, *SEARCH, ("read-first", "dl", "", "Profil"), ("done", "Budi ada di Perencanaan.")
    )
    queued_tasks.clear()
    await browse(world, queued_runs, llm)
    assert queued_tasks == [task_id]
    await run(database, task_id, ScriptedLlm())
    task = await detail(owner, task_id)
    assert task["status"] == "completed", task["events"]
    [step] = task["steps"]
    assert "Budi ada di Perencanaan." in step["output"] and "10003" in step["output"]
    assert task["cost_used"] > 0 and step["cost"] == task["cost_used"]
    assert task["app"]["can_view"] and "10003" in task["app"]["outputs"][0]["value"]
    assert PASSWORD not in str(task)

    shot = await owner.get(task["app"]["screenshot_url"])
    assert shot.status_code == 200 and shot.headers["content-type"] == "image/webp"
    run_page = (await owner.get(f"{ADMIN}/kerja-aplikasi/{task['app']['run_id']}")).json()["data"]
    assert run_page["app_name"] == "Aplikasi Tiruan" and run_page["status"] == "succeeded"
    assert run_page["task_id"] == task_id and run_page["inputs"][0]["label"] == "Perintah"

    viewer = await sign_in("a_viewer")
    hidden = await detail(viewer, task_id)
    assert hidden["app"]["outputs"] == [] and hidden["app"]["screenshot_url"] is None
    assert hidden["steps"][0]["output"] == app_work.HIDDEN and "10003" not in str(hidden)
    assert (await viewer.get(task["app"]["screenshot_url"])).status_code == 403
    assert (await viewer.get(f"{ADMIN}/tugas/{task_id}/berkas")).status_code == 403


async def test_choice_is_checked_and_failures_end_the_task(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    # Buntu pertama ditanyakan, buntu kedua menggagalkan
    await browse(world, queued_runs, BrowserLlm(("fail", "Menu cetak tidak ada.")))
    task = await detail(owner, task_id)
    [question] = pending(task)
    assert question["reason"] == "app_question" and task["status"] == "waiting_approval"
    assert (await decide(owner, question["id"], "approved")).status_code == 422
    answered = await owner.post(
        f"{ADMIN}/kerja-aplikasi/{task['app']['run_id']}/jawab", json={"text": "Coba menu lain."}
    )
    assert answered.status_code == 200, answered.text
    await browse(world, queued_runs, BrowserLlm(("fail", "Menu cetak tidak ada.")))
    task = await detail(owner, task_id)
    assert task["status"] == "failed" and task["steps"][0]["status"] == "failed", task["events"]
    assert "Menu cetak tidak ada." in task["app"]["run_message"]

    body = {
        "title": "Profil pegawai",
        "entry_agent_id": agent,
        "budget_limit": 50_000,
        "app_account_id": account,
    }
    viewer = await sign_in("a_viewer")
    assert (await viewer.post(f"{ADMIN}/tugas/create", json=body)).status_code == 403
    unknown = await owner.post(f"{ADMIN}/tugas/create", json={**body, "app_account_id": agent})
    assert unknown.status_code == 422, unknown.text


async def test_budget_and_stop_end_the_run(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    owner, agent, account, task_id = await start(
        world, sign_in, database, app, queued_runs, budget_limit=500
    )

    class Costly(BrowserLlm):
        async def generate(self, model, system, user, schema, **_):
            return Generation(await self.model(system, user, schema), 3_000_000, 100)

    await browse(world, queued_runs, Costly(*LOGIN))
    task = await detail(owner, task_id)
    assert task["status"] == "stopped_budget", task["events"]
    assert task["app"]["run_status"] in ("failed", "stopped")

    second = await create_task(owner, agent, title="Profil kedua", app_account_id=account)
    await run(database, second, ScriptedLlm())
    run_id = (await detail(owner, second))["app"]["run_id"]
    stopped = await owner.post(f"{ADMIN}/kerja-aplikasi/{run_id}/hentikan")
    assert stopped.status_code == 200, stopped.text
    assert (await detail(owner, second))["status"] == "failed"


async def test_questions_notes_and_approval_before_a_delete(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    app.hidden_write = True
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    viewer = await sign_in("a_viewer")
    script = (*LOGIN, ("click", "Data Pegawai"), ("click", "Lihat profil Budi Teladan"))
    await browse(world, queued_runs, BrowserLlm(*script, ("click", "Perbarui")))
    task = await detail(owner, task_id)
    [question] = pending(task)
    assert question["app"]["question_kind"] == "button" and app.drafts == 0, task["events"]
    hidden = await detail(viewer, task_id)
    [shown] = pending(hidden)
    assert shown["question"] == app_work.HIDDEN and shown["app"]["choices"] == []
    assert "Perbarui" not in str(hidden)

    run_url = f"{ADMIN}/kerja-aplikasi/{task['app']['run_id']}"
    assert (await viewer.post(f"{run_url}/jawab", json={"choice": 1})).status_code == 403
    assert (await owner.post(f"{run_url}/jawab", json={"text": "cari"})).status_code == 422
    assert (await owner.post(f"{run_url}/jawab", json={"choice": 1})).status_code == 200
    assert (await owner.post(f"{run_url}/jawab", json={"choice": 1})).status_code == 409

    # Dilanjutkan: tombol pencarian ditekan, lalu hapus menunggu persetujuan
    await browse(
        world,
        queued_runs,
        BrowserLlm(("click", "Perbarui"), ("click", "Hapus pegawai", "", "", "hapus")),
    )
    task = await detail(owner, task_id)
    [approval] = pending(task)
    assert app.drafts == 1 and app.deleted == [] and approval["reason"] == "app", task["events"]
    assert (await decide(owner, approval["id"], "revise", "perbaiki")).status_code == 422

    notes = (await owner.get(f"{ADMIN}/role/{agent}/catatan-aplikasi")).json()["data"]
    [note] = notes
    assert note["kind"] == "button" and "Perbarui" in note["text"]
    assert (await viewer.get(f"{ADMIN}/role/{agent}/catatan-aplikasi")).status_code == 403
    changed = await owner.put(f"{ADMIN}/catatan-aplikasi/{note['id']}", json={"text": "ubah ini"})
    assert changed.status_code == 409

    decided = await decide(owner, approval["id"], "approved")
    assert decided.status_code == 200, decided.text
    await browse(world, queued_runs, BrowserLlm(("done", "Sudah dihapus."), ("done", "Ok.")))
    await run(database, task_id, ScriptedLlm())
    task = await detail(owner, task_id)
    assert app.deleted == ["3"] and task["status"] == "completed", task["events"]
    assert (await owner.post(f"{ADMIN}/catatan-aplikasi/{note['id']}/hapus")).status_code == 200


async def test_rejecting_presses_nothing_and_data_answers_are_not_kept(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    names = ["Lihat profil Andi Contoh", "Lihat profil Andi Contohan"]
    script = (*LOGIN, ("click", "Data Pegawai"), ("ask", "Andi yang mana?", names))
    await browse(world, queued_runs, BrowserLlm(*script))
    run_id = (await detail(owner, task_id))["app"]["run_id"]
    answered = await owner.post(f"{ADMIN}/kerja-aplikasi/{run_id}/jawab", json={"choice": 2})
    assert answered.status_code == 200, answered.text
    assert (await owner.get(f"{ADMIN}/role/{agent}/catatan-aplikasi")).json()["data"] == []

    llm = BrowserLlm(
        ("click", "Lihat profil Andi Contohan"), ("click", "Hapus pegawai", "", "", "hapus")
    )
    await browse(world, queued_runs, llm)
    assert "10002" in llm.model.prompts[0]
    [approval] = pending(await detail(owner, task_id))
    rejected = await decide(owner, approval["id"], "rejected", "Jangan dihapus.")
    assert rejected.status_code == 200, rejected.text
    task = await detail(owner, task_id)
    assert task["status"] == "failed" and app.deleted == [] and queued_runs == []


async def test_printed_file_is_attached_and_a_wrong_one_waits_for_a_human(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    script = (*LOGIN, ("click", "Data Pegawai"), ("click", "Lihat profil Andi Contoh"))
    wrong = ("done", "Terlampir.", ["Budi Teladan"])
    await browse(world, queued_runs, BrowserLlm(*script, ("click", "Unduh profil"), wrong, wrong))
    task = await detail(owner, task_id)
    [approval] = pending(task)
    assert approval["reason"] == "escalate" and "tidak cocok" in approval["question"]
    [found] = task["app"]["files"]
    assert found["check"] == "mismatch" and found["source"] == "download", found
    assert found["name"].endswith(".csv")

    downloaded = await owner.get(found["url"])
    assert downloaded.status_code == 200 and "10001" in downloaded.text
    assert "attachment" in downloaded.headers["content-disposition"]
    run_page = (await owner.get(f"{ADMIN}/kerja-aplikasi/{task['app']['run_id']}")).json()["data"]
    assert run_page["files"][0]["id"] == found["id"]

    viewer = await sign_in("a_viewer")
    hidden = await detail(viewer, task_id)
    assert hidden["app"]["files"] == [] and (await viewer.get(found["url"])).status_code == 403
    outsider = await sign_in("b_owner")
    assert (await outsider.get(found["url"])).status_code == 404

    assert (await decide(owner, approval["id"], "approved")).status_code == 200
    await run(database, task_id, ScriptedLlm())
    assert (await detail(owner, task_id))["status"] == "completed"


async def test_the_same_command_follows_the_saved_path_and_routines_can_use_apps(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    read = ("read-first", "dl", "", "Profil")
    script = (*LOGIN, *SEARCH, read, ("done", "Ditemukan."))
    await browse(world, queued_runs, BrowserLlm(*script))
    task = await detail(owner, task_id)
    assert any("Jalan pintas disimpan" in e["message"] for e in task["events"]), task["events"]
    paths = (await owner.get(f"{ADMIN}/role/{agent}/jalan-pintas")).json()["data"]
    [path] = paths
    assert path["successful_runs"] == 1 and "Buka tautan Data Pegawai" in path["steps"]
    viewer = await sign_in("a_viewer")
    assert (await viewer.get(f"{ADMIN}/role/{agent}/jalan-pintas")).status_code == 403

    # Tugas rutin dengan perintah yang sama: satu panggilan model saja
    created = await owner.post(
        f"{ADMIN}/tugas-rutin",
        json={
            "title": "Profil Budi Teladan",
            "brief": "Carikan profil pegawai Budi Teladan.",
            "entry_agent_id": agent,
            "budget_limit": 5000,
            "app_account_id": account,
            "rule": {
                "frequency": "dates",
                "dates": ["2099-03-02"],
                "time": "08:00",
                "start_date": "2099-01-01",
            },
        },
    )
    assert created.status_code == 201, created.text
    schedule = created.json()["data"]
    assert schedule["app_account_name"] == "Aplikasi Tiruan"
    queued_tasks.clear()
    started = await owner.post(f"{ADMIN}/tugas-rutin/{schedule['id']}/jalankan")
    assert started.status_code in (200, 201), started.text
    second = queued_tasks[-1]
    await run(database, second, ScriptedLlm())
    llm = BrowserLlm(("done", "Ditemukan lagi."))
    await browse(world, queued_runs, llm)
    task = await detail(owner, second)
    assert len(llm.model.prompts) == 1 and "10003" in task["app"]["outputs"][0]["value"]
    paths = (await owner.get(f"{ADMIN}/role/{agent}/jalan-pintas")).json()["data"]
    assert paths[0]["successful_runs"] == 2

    removed = await owner.post(f"{ADMIN}/jalan-pintas/{path['id']}/hapus")
    assert removed.status_code == 200, removed.text


async def test_routine_is_not_retried_after_a_button_was_pressed(
    world, sign_in, database, app, queued_runs, queued_tasks
):
    agent, account = await prepare(world, app)
    owner = await sign_in("a_member")
    created = await owner.post(
        f"{ADMIN}/tugas-rutin",
        json={
            "title": "Hapus data Budi Teladan",
            "entry_agent_id": agent,
            "budget_limit": 5000,
            "app_account_id": account,
            "rule": {
                "frequency": "dates",
                "dates": DATES,
                "time": "08:00",
                "start_date": "2099-01-01",
            },
        },
    )
    assert created.status_code == 201, created.text
    schedule = created.json()["data"]["id"]

    await dispatch(database, FIRST + MINUTE)
    task_id = queued_tasks[-1]
    await run(database, task_id, ScriptedLlm())
    script = (*LOGIN, ("click", "Data Pegawai"), ("click", "Lihat profil Budi Teladan"))
    await browse(
        world, queued_runs, BrowserLlm(*script, ("click", "Hapus pegawai", "", "", "hapus"))
    )
    [approval] = pending(await detail(owner, task_id))
    assert (await decide(owner, approval["id"], "approved")).status_code == 200
    # Sesudah tombol ditekan, role buntu: putaran gagal
    await browse(world, queued_runs, BrowserLlm(("fail", "Buntu."), ("fail", "Buntu.")))
    run_id = (await detail(owner, task_id))["app"]["run_id"]
    await owner.post(f"{ADMIN}/kerja-aplikasi/{run_id}/hentikan")
    task = await detail(owner, task_id)
    assert task["status"] == "failed" and app.deleted == ["3"], task["events"]
    async with world.sessions() as session:
        assert await session.scalar(select(BrowserRun.submitted_at)) is not None

    await dispatch(database, FIRST + 2 * MINUTE)
    runs = (await owner.get(f"{ADMIN}/tugas-rutin/{schedule}")).json()["data"]["runs"]
    first = next(r for r in runs if r["task_id"] == task_id)
    assert first["status"] == "failed" and "Mungkin sudah terkirim" in first["reason"]


async def test_account_list_is_for_choosing(world, sign_in, app):
    agent, account = await prepare(world, app)
    owner, viewer = await sign_in("a_member"), await sign_in("a_viewer")
    listed = (await owner.get(f"{ADMIN}/role/{agent}/akun-aplikasi")).json()["data"]
    assert listed == {
        "accounts": [{"id": account, "name": "Aplikasi Tiruan", "locked": False}],
        "can_manage": True,
    }
    seen = (await viewer.get(f"{ADMIN}/role/{agent}/akun-aplikasi")).json()["data"]
    assert seen["can_manage"] is False
    outsider = await sign_in("b_owner")
    assert (await outsider.get(f"{ADMIN}/role/{agent}/akun-aplikasi")).status_code == 404


async def test_the_browser_stays_open_while_waiting_for_the_owner(
    world, sign_in, database, app, queued_runs, queued_tasks, monkeypatch
):
    owner, agent, account, task_id = await start(world, sign_in, database, app, queued_runs)
    llm = BrowserLlm(
        *LOGIN,
        ("ask", "Pegawai yang mana?"),
        *SEARCH,
        ("read-first", "dl", "", "Profil"),
        ("done", "Budi ada di Perencanaan."),
    )
    run_id = queued_runs.pop(0)
    answers = []

    async def answer_between_polls(_seconds):
        # Database uji memakai satu sambungan: pemilik menjawab di sela peramban menunggu
        assert not answers, "Jawaban tidak diambil oleh peramban yang ditahan."
        answers.append(
            await owner.post(
                f"{ADMIN}/kerja-aplikasi/{run_id}/jawab", json={"text": "Budi Teladan."}
            )
        )
        assert answers[0].status_code == 200, answers[0].text
        # Pesan antrean dari jawaban itu tidak boleh merebut putaran yang masih ditahan
        assert await runner._claim(world.sessions, run_id) is None

    monkeypatch.setattr(
        runner,
        "asyncio",
        SimpleNamespace(sleep=answer_between_polls, wait_for=asyncio.wait_for),
    )
    await runner.execute(world.sessions, run_id, lambda: llm, MockEmbedding, hold_seconds=180)
    assert answers
    await run(database, task_id, ScriptedLlm())
    task = await detail(owner, task_id)
    assert task["status"] == "completed", task["events"]
    # Pekerjaan lanjut di halaman yang sama, tanpa membuka ulang aplikasi
    assert any(live.HELD in prompt for prompt in llm.model.prompts)
    assert not any(live.RESUMED in prompt for prompt in llm.model.prompts)
    assert "Budi ada di Perencanaan." in task["steps"][0]["output"]
