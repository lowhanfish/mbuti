"""
Menjalankan perintah role di dalam pembatas: hanya folder kerjanya yang bisa dibaca dan ditulis.

macOS memakai `sandbox-exec` (profil di bawah); Linux memakai `bwrap` bila ada. Tanpa salah satunya
perintah ditolak, bukan dijalankan tanpa pembatas. Variabel lingkungan worker tidak diwariskan
(`.env` dan kuncinya tidak terlihat), dan HOME diarahkan ke folder kerja.
"""

import asyncio
import contextlib
import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings

# Tempat data pengguna dan server di macOS: tidak boleh dibaca dari ruang kerja. Sisa sistem
# (program, pustaka) tetap terbaca agar node, python, dan git bisa jalan.
HIDDEN = ("/Users", "/Volumes", "/private/var/root", "/home", "/root", "/srv", "/opt/mbuti")
KEPT_ENV = ("LANG", "TZ")
DEFAULT_PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

NO_SANDBOX = (
    "Pembatas ruang kerja tidak tersedia di mesin ini, jadi perintah tidak dijalankan "
    "(macOS: sandbox-exec, Linux: bwrap)."
)


class SandboxUnavailable(RuntimeError):
    pass


@dataclass
class Outcome:
    code: int
    output: str
    timed_out: bool = False


def _tool_dirs() -> list[str]:
    """Folder program yang dipasang di tempat tersembunyi (mis. node lewat nvm di HOME)."""
    found = []
    for name in ("node", "npm", "python3", "git", "ffmpeg"):
        path = shutil.which(name)
        if path:
            # Folder induk dari bin/, mis. ~/.nvm/versions/node/v20/ untuk node
            found.append(str(Path(path).resolve().parent.parent))
    return sorted({d for d in found if d.startswith(HIDDEN)})


def _profile(root: Path) -> str:
    """Aturan terakhir yang cocok menang: tolak dulu, lalu izinkan folder kerja dan program."""
    hidden = " ".join(f'(subpath "{p}")' for p in HIDDEN)
    tools = " ".join(f'(subpath "{p}")' for p in _tool_dirs())
    allowed = f"(allow file-read* {tools})" if tools else ""
    return f"""(version 1)
(allow default)
(deny file-read* {hidden})
(deny file-write*)
(allow file-read-metadata)
{allowed}
(allow file-read* file-write* (subpath "{root}"))
(allow file-write* (literal "/dev/null") (literal "/dev/tty") (regex #"^/dev/fd/"))
"""


def _environment(root: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k in KEPT_ENV}
    temp = str(root / ".tmp")
    env.update(
        HOME=str(root),
        TMPDIR=temp,
        PATH=DEFAULT_PATH + ":" + ":".join(f"{d}/bin" for d in _tool_dirs()),
        npm_config_cache=str(root / ".npm"),
        CI="1",
        # Paket yang harus dikompilasi dari sumber memakan puluhan menit: pip menolaknya
        # dan role memilih paket lain yang sudah jadi
        PIP_ONLY_BINARY=":all:",
        PIP_DISABLE_PIP_VERSION_CHECK="1",
    )
    return env


def _argv(root: Path, command: str) -> list[str]:
    if sys.platform == "darwin" and shutil.which("sandbox-exec"):
        return ["sandbox-exec", "-p", _profile(root), "/bin/bash", "-c", command]
    if shutil.which("bwrap"):
        binds = [
            x for p in ("/usr", "/bin", "/lib", "/lib64", "/etc") for x in ("--ro-bind-try", p, p)
        ]
        return [
            "bwrap", *binds, "--bind", str(root), str(root), "--proc", "/proc", "--dev", "/dev",
            "--unshare-all", "--share-net", "--die-with-parent", "--chdir", str(root),
            "/bin/bash", "-c", command,
        ]  # fmt: skip
    raise SandboxUnavailable(NO_SANDBOX)


def run_program(root: Path, argv: list[str], timeout: int) -> subprocess.CompletedProcess:
    """
    Satu program di dalam pembatas, keluarannya mentah (bytes). Untuk program yang dipanggil
    server tetapi berkasnya bisa ditulis role (mis. ffmpeg atau skrip di folder kerja).
    """
    return subprocess.run(
        _argv(root, shlex.join(argv)),
        cwd=root,
        env=_environment(root),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=timeout,
        start_new_session=True,
        check=False,
    )


def _kill_all(pid: int) -> None:
    """Hentikan perintah beserta seluruh turunannya, termasuk yang pindah kelompok proses."""
    victims = {pid}
    with contextlib.suppress(Exception):
        table = subprocess.run(
            ["ps", "-axo", "pid=,ppid="], capture_output=True, text=True, timeout=10
        ).stdout
        pairs = [tuple(map(int, line.split())) for line in table.splitlines() if line.strip()]
        grew = True
        while grew:
            grew = False
            for child, parent in pairs:
                if parent in victims and child not in victims:
                    victims.add(child)
                    grew = True
    for victim in victims:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.kill(victim, 9)
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pid, 9)


async def run(root: Path, command: str, timeout: int | None = None) -> Outcome:
    """Jalankan satu perintah di folder kerja; keluarannya dipotong, waktunya dibatasi."""
    argv = _argv(root, command)
    limit = timeout or settings.WORKSPACE_COMMAND_SECONDS
    process = await asyncio.create_subprocess_exec(
        *argv,
        cwd=root,
        env=_environment(root),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        raw, _ = await asyncio.wait_for(process.communicate(), limit)
        timed_out = False
    except TimeoutError:
        # Seluruh kelompok proses dihentikan, termasuk yang dilahirkan perintah itu
        _kill_all(process.pid)
        # Turunan yang lepas dari kelompoknya bisa memegang pipa; jangan menunggunya selamanya
        try:
            raw, _ = await asyncio.wait_for(process.communicate(), 5)
        except TimeoutError:
            raw = b"(perintah dihentikan karena melewati batas waktu)"
        timed_out = True
    text = raw.decode("utf-8", errors="replace")
    keep = settings.WORKSPACE_OUTPUT_CHARS
    if len(text) > keep:
        # Awal dan akhir paling berguna: perintah dan galatnya
        text = text[: keep // 2] + "\n... (dipotong) ...\n" + text[-keep // 2 :]
    return Outcome(process.returncode if process.returncode is not None else -1, text, timed_out)
