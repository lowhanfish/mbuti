"""
Skill ruang kerja: folder berisi `SKILL.md` (nama dan kapan dipakai di bagian atas, lalu langkah
kerja) beserta skrip dan contoh pendukung, mengikuti bentuk skill di Claude, Codex, dan
Antigravity. Pustaka skill ada di `server/skills/`; tiap tugas menyalinnya ke `skill/` di folder
kerja role, dan role membaca skill yang cocok dengan tugasnya.
"""

import shutil
from pathlib import Path

from app.core.config import settings

TARGET = "skill"
DESCRIPTION_LIMIT = 400


def stage(root: Path) -> None:
    """Salin pustaka skill terbaru ke folder kerja (salinan lama dibuang)."""
    target = root / TARGET
    if target.exists():
        shutil.rmtree(target)
    if settings.SKILLS_DIR.is_dir():
        shutil.copytree(settings.SKILLS_DIR, target)


def _frontmatter(text: str) -> dict[str, str]:
    """Isian `nama: nilai` di antara dua baris `---` paling atas."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    found: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, _, value = line.partition(":")
        if value:
            found[key.strip()] = value.strip()
    return found


def listing(root: Path) -> list[str]:
    """Satu baris per skill yang tersedia: nama, kapan dipakai, dan di mana membacanya."""
    lines: list[str] = []
    for manual in sorted((root / TARGET).glob("*/SKILL.md")):
        meta = _frontmatter(manual.read_text(encoding="utf-8", errors="replace"))
        name = meta.get("name") or manual.parent.name
        about = meta.get("description", "")[:DESCRIPTION_LIMIT]
        lines.append(f"- {name}: {about} (baca {TARGET}/{manual.parent.name}/SKILL.md)")
    return lines
