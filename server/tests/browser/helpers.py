"""Pengganti worker dan model untuk menguji mesin peramban tanpa database."""

import re
from dataclasses import dataclass, field

from app.core.totp import TotpKey
from app.services.vault.secrets import Credentials
from scripts.aplikasi_tiruan import PASSWORD, TOTP_SECRET, USERNAME, MockApp


@dataclass
class FakeHooks:
    otp: str | None = None
    events: list[tuple] = field(default_factory=list)
    shots: list[bytes] = field(default_factory=list)
    submitted: int = 0
    asked_otp: int = 0
    memory: dict | None = None
    files: list[dict] = field(default_factory=list)
    checks: dict = field(default_factory=dict)

    async def event(self, message, status="done", step_no=None, shot=None) -> int:
        self.events.append((message, status, step_no))
        if shot:
            self.shots.append(shot)
        return len(self.events)

    async def checkpoint(self) -> None:
        pass

    async def before_risk(self) -> None:
        self.submitted += 1

    async def remember(self, memory) -> None:
        self.memory = memory

    async def keep_file(self, name, extension, source, data) -> str:
        self.files.append({"name": name, "source": source, "data": data})
        return str(len(self.files))

    async def check_file(self, file_id, check, detail) -> None:
        self.checks[file_id] = (check, detail)

    async def wait_otp(self, question, shot) -> str | None:
        self.asked_otp += 1
        return self.otp


class ScriptedModel:
    """
    Menjawab menurut naskah `(tindakan, nama elemen, sumber, kunci atau teks)`. Nomor elemen
    dicari di permintaan, seperti yang dilakukan model sungguhan.
    """

    def __init__(self, *script: tuple):
        self.script = list(script)
        self.prompts: list[str] = []
        self.images: list[bool] = []

    @staticmethod
    def _ref(name: str, user: str) -> int:
        found = re.search(rf'^\[(\d+)\] \S+ "{re.escape(name)}"', user, re.MULTILINE)
        assert found, f"Elemen {name!r} tidak ada di halaman:\n{user}"
        return int(found.group(1))

    async def __call__(self, system: str, user: str, schema: dict, images=None) -> dict:
        # Pemeriksaan jawaban tidak memakai giliran naskah
        if "sesuai" in schema.get("properties", {}):
            return {"sesuai": True, "alasan": ""}
        self.prompts.append(user)
        self.images.append(bool(images))
        if not self.script:
            return {"action": "done"}
        action, name, source, value, effect = (*self.script.pop(0), "", "", "", "")[:5]
        if action in ("done", "fail"):
            # Untuk done, `source` berisi istilah yang harus ada di berkas
            return {"action": action, "reason": name, "answer": name, "expect": source or []}
        if action == "ask":
            # `name` = pertanyaan, `source` = nama elemen pilihan, `value` = topik
            picked = [self._ref(item, user) for item in source or []]
            return {"action": "ask", "question": name, "choices": picked, "topic": value or "data"}
        if action in ("wait", "scroll"):
            return {"action": action, "text": name}
        if action == "key":
            # `name` = tombol papan ketik, `source` = nama kolom yang difokuskan
            ref = {"element": self._ref(source, user)} if source else {}
            return {"action": "key", "text": name, **ref}
        if action == "mouse":
            # `name` = [x, y] skala 0-1000, `source` = efek
            return {"action": "mouse", "x": name[0], "y": name[1], "effect": source or "baca"}
        if action in ("type", "script", "fetch"):
            return {"action": action, "text": name}
        if action == "hover-text":
            return {"action": "hover", "text": name}
        if action == "open":
            return {"action": "open", "text": name}
        if action == "click-name":
            # Model kadang menyebut nama tombolnya tanpa nomor elemen
            return {"action": "click", "text": name}
        if action == "read-page":
            # Nomor yang tidak ada di halaman, mis. bagian utama yang tidak bertanda main
            return {"action": "read", "element": 999, "text": name}
        if action == "read-first":
            # Bagian yang namanya berubah menurut isi dicari lewat jenisnya
            found = re.search(rf"^\[(\d+)\] {name} ", user, re.MULTILINE)
            assert found, f"Bagian {name!r} tidak ada di halaman:\n{user}"
            return {"action": "read", "element": int(found.group(1)), "text": value}
        found = re.search(rf'^\[(\d+)\] \S+ "{re.escape(name)}"', user, re.MULTILINE)
        assert found, f"Elemen {name!r} tidak ada di halaman:\n{user}"
        answer = {"action": action, "element": int(found.group(1)), "source": source}
        answer["text" if source == "text" or action == "read" else "key"] = value
        if effect:
            answer["effect"] = effect
        return answer


def credentials(app: MockApp, *, totp: bool = False, password: str = PASSWORD) -> Credentials:
    return Credentials(
        url=f"{app.url}/masuk",
        origins=frozenset({app.url}),
        username=USERNAME,
        password=password,
        totp=TotpKey(TOTP_SECRET) if totp else None,
    )


LOGIN = (
    ("fill", "Username", "secret", "username"),
    ("fill", "Password", "secret", "password"),
    ("click", "Masuk"),
)
