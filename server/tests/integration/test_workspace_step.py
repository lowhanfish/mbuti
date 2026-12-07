"""Langkah kerja di ruang kerja kode: pemicu, berkas hasil menjadi lampiran, dan kegagalan."""

import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models import Agent, AgentSkill, TaskAttachment
from app.services.workspace import loop, step
from app.workers import browser as browser_worker
from tests.integration.tasks import ScriptedLlm, create_task, detail, run
from tests.integration.world import add_agents


@pytest.fixture(autouse=True)
def folder(monkeypatch: pytest.MonkeyPatch, tmp_path):
    monkeypatch.setattr(settings, "WORKSPACE_DIR", tmp_path / "ruang")


@pytest.fixture
def queued_workspace(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    queued: list[tuple[str, str]] = []
    monkeypatch.setattr(
        browser_worker.execute_workspace, "apply_async", lambda args, **_: queued.append(args)
    )
    return queued


async def give_skill(world, agent_id: str) -> None:
    async with world.sessions() as session:
        agent = await session.get(Agent, uuid.UUID(agent_id))
        session.add(
            AgentSkill(
                revision_id=agent.active_revision_id,
                key="video",
                name="Membuat video",
                tools=[{"key": step.TOOL_KEY, "name": "Ruang kerja"}],
            )
        )
        await session.commit()


async def start(world, client, database, queued_workspace):
    [agent] = await add_agents(world, "a", "Rani")
    await give_skill(world, agent)
    task_id = await create_task(client, agent)
    await run(database, task_id, ScriptedLlm())
    [(queued_task, queued_step)] = queued_workspace
    assert queued_task == task_id
    return task_id, uuid.UUID(queued_step)


async def test_files_in_the_output_folder_become_task_attachments(
    world, sign_in, database, queued_workspace
):
    client = await sign_in("a_member")
    task_id, step_id = await start(world, client, database, queued_workspace)

    async def drive(root, instruction, ask):
        (root / "hasil" / "video.mp4").write_bytes(b"isi video")
        return loop.Result(ok=True, answer="Video selesai.", files=[root / "hasil" / "video.mp4"])

    await step.execute(database, uuid.UUID(task_id), step_id, lambda: None, drive=drive)
    await run(database, task_id, ScriptedLlm())

    task = await detail(client, task_id)
    assert task["status"] == "completed"
    assert "Video selesai." in task["steps"][0]["output"]
    [item] = [a for a in task["attachments"] if a["source"] == "hasil"]
    assert item["file_name"] == "video.mp4"
    assert item["download"].endswith(f"/{item['id']}/berkas")
    response = await client.get(item["download"])
    assert response.status_code == 200 and response.content == b"isi video"


async def test_a_failed_workspace_ends_the_step(world, sign_in, database, queued_workspace):
    client = await sign_in("a_member")
    task_id, step_id = await start(world, client, database, queued_workspace)

    async def drive(root, instruction, ask):
        return loop.Result(ok=False, answer="Tidak bisa membuat videonya.")

    await step.execute(database, uuid.UUID(task_id), step_id, lambda: None, drive=drive)
    await run(database, task_id, ScriptedLlm())

    task = await detail(client, task_id)
    assert task["status"] == "failed"
    async with database() as session:
        assert not (await session.scalars(select(TaskAttachment))).all()
