"""Pemetaan nama alat ke katalog (kontrak 16.2)."""

import pytest

from app.services.tools.catalog import CATALOG, map_tool, weakest_support


@pytest.mark.parametrize(
    ("requested", "name", "support"),
    [
        ("Ms Word", "Dokumen: DOCX", "supported"),
        ("pdf", "Dokumen: PDF", "supported"),
        ("  Canva  ", "Media: gambar dan poster", "upcoming"),
        ("foto lapangan", "Baca gambar", "supported"),
        ("AutoCAD", "Baca gambar", "substitute"),
        ("WhatsApp", "WhatsApp", "unsupported"),
        ("Kalkulator", "Kalkulator", "unsupported"),
    ],
)
def test_map_tool(requested: str, name: str, support: str) -> None:
    tool = map_tool(requested)

    assert (tool["name"], tool["support"]) == (name, support)
    assert tool["requested"] == requested.strip()


def test_weakest_support_and_catalog() -> None:
    tools = [map_tool("Excel"), map_tool("AutoCAD")]

    assert weakest_support(tools) == "substitute"
    assert weakest_support([]) == "supported"
    assert len({tool.key for tool in CATALOG}) == len(CATALOG)


def test_listed_tools_are_kept_on_the_first_skill():
    from app.services.formation.job import keep_listed_tools

    skills = [
        {"tools": [map_tool("Canva")], "support": "upcoming"},
        {"tools": [], "support": "supported"},
    ]
    keep_listed_tools(skills, ["canva", "Kalkulator"])

    assert [t["requested"] for t in skills[0]["tools"]] == ["Canva", "Kalkulator"]
    assert skills[0]["support"] == "unsupported" and skills[1]["tools"] == []
