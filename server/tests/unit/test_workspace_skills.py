"""Skill ruang kerja: disalin ke folder kerja dan didaftarkan di prompt role."""

from app.core.config import settings
from app.services.workspace import loop, skills

MANUAL = "---\nname: video-html\ndescription: Membuat video dari HTML.\n---\n# Langkah\n1. Mulai."


def make_library(path):
    (path / "video-html").mkdir(parents=True)
    (path / "video-html" / "SKILL.md").write_text(MANUAL)
    (path / "video-html" / "render.js").write_text("// perender")


def test_stage_copies_the_library_and_lists_skills(tmp_path, monkeypatch):
    library, root = tmp_path / "pustaka", tmp_path / "root"
    root.mkdir()
    make_library(library)
    monkeypatch.setattr(settings, "SKILLS_DIR", library)
    (root / "skill").mkdir()
    (root / "skill" / "usang.txt").write_text("lama")

    skills.stage(root)

    assert (root / "skill" / "video-html" / "render.js").is_file()
    assert not (root / "skill" / "usang.txt").exists()
    assert skills.listing(root) == [
        "- video-html: Membuat video dari HTML. (baca skill/video-html/SKILL.md)"
    ]


def test_prompt_lists_skills_but_not_their_files(tmp_path, monkeypatch):
    library, root = tmp_path / "pustaka", tmp_path / "root"
    root.mkdir()
    make_library(library)
    monkeypatch.setattr(settings, "SKILLS_DIR", library)
    skills.stage(root)

    prompt = loop._prompt("Buat video", root, [], "")

    assert "Skill yang tersedia" in prompt and "video-html: Membuat video dari HTML." in prompt
    assert "render.js" not in prompt


def test_provider_choice_follows_the_setting_and_the_key(monkeypatch):
    from pydantic import SecretStr

    from app.services.workspace import step

    monkeypatch.setattr(settings, "WORKSPACE_PROVIDER", "local")
    assert step.provider_kind() == "local" and not step.uses_openrouter()

    monkeypatch.setattr(settings, "WORKSPACE_PROVIDER", "auto")
    monkeypatch.setattr(settings, "OPENROUTER_API", SecretStr(""))
    assert step.provider_kind() == "gemini"
    monkeypatch.setattr(settings, "OPENROUTER_API", SecretStr("kunci"))
    assert step.provider_kind() == "openrouter" and step.uses_openrouter()
