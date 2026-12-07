"""Folder kerja per role dan jalur aman di dalamnya."""

import uuid
from pathlib import Path

from app.core.config import settings

# Folder yang dibuat program; isinya bukan karya role
INPUT_DIR = "masukan"
OUTPUT_DIR = "hasil"
TEMP_DIR = ".tmp"

MAX_TREE_ENTRIES = 80
# Folder pustaka dan alat terpasang bukan karya role; "skill" ditunjukkan lewat daftar skill
IGNORED = {
    "node_modules",
    ".git",
    TEMP_DIR,
    ".npm",
    ".cache",
    "__pycache__",
    "venv",
    ".venv",
    "Library",
    "tools",
    "skill",
}


class OutsideFolder(ValueError):
    """Jalur yang diminta keluar dari folder kerja."""


def root_of(organization_id: uuid.UUID, agent_id: uuid.UUID) -> Path:
    path = (settings.WORKSPACE_DIR / str(organization_id) / str(agent_id)).resolve()
    for name in (INPUT_DIR, OUTPUT_DIR, TEMP_DIR):
        (path / name).mkdir(parents=True, exist_ok=True)
    return path


def inside(root: Path, relative: str) -> Path:
    """Jalur di dalam folder kerja; tautan simbolik dan `..` yang keluar ditolak."""
    if not relative or relative.startswith(("/", "~")):
        raise OutsideFolder(relative)
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise OutsideFolder(relative)
    return path


def tree(root: Path) -> list[str]:
    """Daftar berkas karya role (tanpa paket terpasang), untuk ditunjukkan ke model."""
    found: list[str] = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in IGNORED for part in relative.parts) or not path.is_file():
            continue
        found.append(f"{relative} ({path.stat().st_size} bita)")
        if len(found) >= MAX_TREE_ENTRIES:
            found.append("...")
            break
    return found


def outputs(root: Path) -> list[Path]:
    """Berkas di folder hasil."""
    folder = root / OUTPUT_DIR
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.is_symlink())
