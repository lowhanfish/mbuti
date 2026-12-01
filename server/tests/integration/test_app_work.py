"""Kerja langsung di aplikasi dalam tugas (E4d, kontrak API bagian 24)."""

import pytest
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from app.services.browser import runner
from app.services.engine import app_work
from app.services.llm.embedding import MockEmbedding
from app.services.llm.generation import Generation
from scripts.aplikasi_tiruan import PASSWORD, MockApp
from tests.browser.helpers import LOGIN, ScriptedModel
from tests.browser.test_live import SEARCH
from tests.integration.tasks import ScriptedLlm, create_task, detail, events, run
from tests.integration.test_flows import prepare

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

    async def generate(self, model, system, user, schema):
        return Generation(await self.model(system, user, schema), 1000, 100)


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
    run_page = (await owner.get(f"{ADMIN}/alur-jalan/{task['app']['run_id']}")).json()["data"]
    assert run_page["mode"] == "live" and run_page["flow_id"] is None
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
    both = await owner.post(f"{ADMIN}/tugas/create", json={**body, "flow_id": account})
    assert both.status_code == 422, both.text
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
        async def generate(self, model, system, user, schema):
            return Generation(await self.model(system, user, schema), 3_000_000, 100)

    await browse(world, queued_runs, Costly(*LOGIN))
    task = await detail(owner, task_id)
    assert task["status"] == "stopped_budget", task["events"]
    assert task["app"]["run_status"] in ("failed", "stopped")

    second = await create_task(owner, agent, title="Profil kedua", app_account_id=account)
    await run(database, second, ScriptedLlm())
    run_id = (await detail(owner, second))["app"]["run_id"]
    stopped = await owner.post(f"{ADMIN}/alur-jalan/{run_id}/hentikan")
    assert stopped.status_code == 200, stopped.text
    assert (await detail(owner, second))["status"] == "failed"
