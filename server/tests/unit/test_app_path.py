"""Langkah mana yang boleh menjadi jalan pintas (E4g)."""

from app.services.browser.live import _question, shortcut
from app.services.browser.steps import new_step


def step(action, name, **values):
    return new_step(action, {"role": "textbox", "name": name, "selector": f"#{name}"}, **values)


def test_a_path_stops_before_a_value_not_written_in_the_command():
    actions = [
        step("fill", "Username", source="secret", key="username"),
        step("fill", "Cari", source="text", text="budi  teladan"),
        step("click", "Cari"),
        step("fill", "Uraian", source="text", text="Ringkasan buatan role"),
        step("click", "Kirim"),
    ]
    kept = shortcut(actions, "Carikan profil Budi Teladan")
    assert [a["target"]["name"] for a in kept] == ["Username", "Cari", "Cari"]


def test_a_question_is_found_wherever_the_model_put_it():
    assert _question({"question": "Yang A?"}) == "Yang A?"
    assert _question({"text": "", "reason": "Yang B?"}) == "Yang B?"
    assert _question({"choices": [3, 4]}) == "Yang mana yang dimaksud?"
    assert _question({}) == ""
