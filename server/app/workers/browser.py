"""
Pekerjaan aplikasi luar (antrean `browser`). Jalankan dengan `--concurrency` kecil: tiap
putaran membuka satu Chromium.
"""

import logging
import uuid

from app.core.config import settings
from app.services.browser import runner
from app.services.llm.generation import get_llm_provider
from app.services.workspace import step as workspace_step
from app.workers.celery_app import celery_app
from app.workers.execution import _run

logger = logging.getLogger("mbuti.worker.browser")

# Termasuk menunggu kode OTP dan menahan peramban selagi menunggu jawaban pemilik
SOFT_LIMIT_SECONDS = 2 * 60 * 60


@celery_app.task(
    name="app.workers.browser.execute_browser_run",
    soft_time_limit=SOFT_LIMIT_SECONDS,
    time_limit=SOFT_LIMIT_SECONDS + 60,
)
def execute_browser_run(run_id: str) -> None:
    _run(
        lambda sessions: runner.execute(
            sessions,
            uuid.UUID(run_id),
            get_llm_provider,
            hold_seconds=settings.BROWSER_HOLD_SECONDS,
            run_seconds=SOFT_LIMIT_SECONDS,
        )
    )


@celery_app.task(name="app.workers.browser.recover_browser_runs")
def recover_browser_runs() -> int:
    queued = _run(runner.recover)
    for run_id in queued:
        execute_browser_run.apply_async(args=[run_id])
    return len(queued)


@celery_app.task(
    name="app.workers.browser.execute_workspace",
    soft_time_limit=SOFT_LIMIT_SECONDS,
    time_limit=SOFT_LIMIT_SECONDS + 60,
)
def execute_workspace(task_id: str, step_id: str) -> None:
    _run(
        lambda sessions: workspace_step.execute(
            sessions, uuid.UUID(task_id), uuid.UUID(step_id), get_llm_provider
        )
    )
