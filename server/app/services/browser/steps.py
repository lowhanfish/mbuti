"""Bentuk satu tindakan dan keterangannya. Keterangan dibuat program, bukan model."""


def new_step(action: str, element: dict | None = None, **values) -> dict:
    target = None
    if element is not None:
        target = {key: element.get(key, "") for key in ("role", "name", "selector", "tag")}
    return {
        "action": action,
        "target": target,
        "source": "",
        "key": "",
        "text": "",
        "login": False,
        "label": "",
        **values,
    }


def name_of(step: dict) -> str:
    target = step.get("target") or {}
    return target.get("name") or "tanpa nama"


def describe(step: dict) -> str:
    action, name = step["action"], name_of(step)
    if action == "open":
        return f"Buka {step['text']}"[:300]
    if action == "fill":
        return f"Isi kolom {name}"
    if action == "select":
        return f"Pilih di {name}"
    if action == "check":
        return f"Centang {name}"
    if action == "read":
        return f"Baca {step['label'] or name}"
    if action == "hover":
        return f"Arahkan kursor ke {name}"
    if (step.get("target") or {}).get("role") == "link":
        return f"Buka tautan {name}"
    return f"Tekan tombol {name}"
