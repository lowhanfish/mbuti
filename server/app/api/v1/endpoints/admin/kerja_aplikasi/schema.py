"""Kerja di aplikasi luar: putaran, berkas, catatan, dan jalan pintas (kontrak API bagian 22)."""

import datetime
import re
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, field_validator

from app.api.v1.common import RequestModel

OTP = re.compile(r"^[A-Za-z0-9]{4,12}$")

RunStatus = Literal[
    "queued",
    "running",
    "waiting_approval",
    "waiting_otp",
    "waiting_answer",
    "succeeded",
    "failed",
    "stopped",
]


class DecisionRequest(RequestModel):
    decision: Literal["approved", "rejected"]


class OtpRequest(RequestModel):
    code: SecretStr

    @field_validator("code")
    @classmethod
    def check_code(cls, value: SecretStr) -> SecretStr:
        text = value.get_secret_value().strip()
        if not OTP.match(text):
            raise ValueError("Kode OTP 4 sampai 12 huruf atau angka.")
        return SecretStr(text)


class NamedValue(BaseModel):
    label: str
    value: str


class RunEvent(BaseModel):
    no: int
    step_no: int | None
    message: str
    status: Literal["done", "waiting", "blocked", "failed"]
    screenshot_url: str | None
    created_at: datetime.datetime


class RunChoice(BaseModel):
    no: int
    label: str


class RunPending(BaseModel):
    kind: Literal["approval", "access", "otp", "question", "button"]
    question: str
    values: list[NamedValue]
    choices: list[RunChoice] = []
    screenshot_url: str | None
    expires_at: datetime.datetime | None = None


class AppFileItem(BaseModel):
    id: str
    name: str
    mime_type: str
    size_bytes: int
    source: Literal["download", "new_tab", "print"]
    check: Literal["matched", "mismatch", "unchecked"]
    check_detail: str
    url: str


class AccountOption(BaseModel):
    id: str
    name: str
    locked: bool


class AccountList(BaseModel):
    accounts: list[AccountOption]
    can_manage: bool


class RunDetail(BaseModel):
    id: str
    status: RunStatus
    message: str
    task_id: str
    app_name: str
    role_id: str
    role_name: str
    created_by_name: str
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    inputs: list[NamedValue]
    events: list[RunEvent]
    outputs: list[NamedValue]
    pending: RunPending | None
    files: list[AppFileItem] = []
    can_decide: bool


class AnswerRequest(RequestModel):
    # Keduanya kosong berarti "bukan semuanya"
    choice: int | None = None
    text: str = Field(default="", max_length=500)


class NoteUpdate(RequestModel):
    text: str

    @field_validator("text")
    @classmethod
    def check_text(cls, value: str) -> str:
        if not 5 <= len(value) <= 1000:
            raise ValueError("Isi catatan 5 sampai 1000 karakter.")
        return value


class NoteItem(BaseModel):
    id: str
    account_id: str
    account_name: str
    kind: Literal["how", "button"]
    text: str
    answered_by_name: str
    updated_at: datetime.datetime


class PathItem(BaseModel):
    id: str
    account_id: str
    account_name: str
    command: str
    steps: list[str]
    successful_runs: int
    updated_at: datetime.datetime
