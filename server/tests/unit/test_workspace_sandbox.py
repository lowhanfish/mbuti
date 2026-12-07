"""Ruang kerja kode: program role hanya melihat folder kerjanya sendiri."""

import shutil
import sys
import uuid

import pytest

from app.core.config import SERVER_DIR, settings
from app.services.workspace import folder, sandbox

pytestmark = pytest.mark.skipif(
    not (shutil.which("sandbox-exec") if sys.platform == "darwin" else shutil.which("bwrap")),
    reason="pembatas ruang kerja tidak ada di mesin ini",
)


@pytest.fixture
def root():
    path = folder.root_of(uuid.uuid4(), uuid.uuid4())
    yield path
    shutil.rmtree(path.parent, ignore_errors=True)


async def test_commands_run_inside_the_folder_and_keep_files(root):
    done = await sandbox.run(root, "echo isi > hasil/a.txt && cat hasil/a.txt")
    assert done.code == 0 and done.output.strip() == "isi"
    assert [p.name for p in folder.outputs(root)] == ["a.txt"]


async def test_other_folders_and_server_secrets_cannot_be_read(root):
    settings.WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    secret = settings.WORKSPACE_DIR / f"rahasia-{uuid.uuid4().hex}.txt"
    secret.write_text("kunci-rahasia")
    sibling = folder.root_of(uuid.uuid4(), uuid.uuid4())
    (sibling / "hasil" / "milik-role-lain.txt").write_text("bukan untukmu")
    try:
        for target in (
            secret,
            sibling / "hasil" / "milik-role-lain.txt",
            SERVER_DIR / ".env",
        ):
            done = await sandbox.run(root, f"cat '{target}'")
            assert done.code != 0 and "kunci-rahasia" not in done.output.replace(str(target), "")
            assert "bukan untukmu" not in done.output
        # Menulis di luar folder kerja juga ditolak
        done = await sandbox.run(root, f"echo x > '{secret.parent}/dilarang.txt'")
        assert done.code != 0 and not (secret.parent / "dilarang.txt").exists()
    finally:
        secret.unlink(missing_ok=True)
        shutil.rmtree(sibling.parent, ignore_errors=True)


async def test_worker_environment_is_not_inherited(root, monkeypatch):
    monkeypatch.setenv("MBUTI_RAHASIA_UJI", "nilai-rahasia")
    done = await sandbox.run(root, "env")
    assert "nilai-rahasia" not in done.output and f"HOME={root}" in done.output


async def test_a_runaway_command_is_stopped(root):
    done = await sandbox.run(root, "sleep 30", timeout=1)
    assert done.timed_out


def test_paths_cannot_leave_the_folder(root):
    for bad in ("../x", "/etc/passwd", "~/x", "hasil/../../x"):
        with pytest.raises(folder.OutsideFolder):
            folder.inside(root, bad)
    assert folder.inside(root, "hasil/video.mp4").is_relative_to(root)
