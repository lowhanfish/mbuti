"""WhatsApp: nomor, aturan role, permintaan, dan pesan (kontrak bagian 22)."""

import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.api.v1.common import RequestModel


class NumberItem(BaseModel):
    id: str
    member_id: str
    member_name: str
    phone: str
    label: str
    status: str
    verified_at: datetime.datetime | None
    is_mine: bool


class NumberCreate(RequestModel):
    phone: str = Field(min_length=6, max_length=24)
    label: str = Field(default="", max_length=60)


class NumberVerify(RequestModel):
    code: str = Field(min_length=4, max_length=8)


class RoleRule(BaseModel):
    agent_id: str
    agent_name: str
    agent_title: str
    owner_member_id: str | None
    owner_name: str | None
    number_id: str | None
    number_phone: str | None
    owner_gate: bool
    can_edit: bool


class RoleRuleUpdate(RequestModel):
    number_id: str | None = None
    owner_gate: bool = False


class Summary(BaseModel):
    channel: str
    # Pesan tiruan hanya tercatat di aplikasi; masuknya disimulasikan dari halaman ini
    simulator: bool
    numbers: list[NumberItem]
    roles: list[RoleRule]
    open_requests: int


class RequestItem(BaseModel):
    id: str
    approval_id: str
    code: str
    task_id: str
    task_title: str
    agent_name: str
    member_name: str
    version: int
    status: str
    reminders: int
    created_at: datetime.datetime
    decided_at: datetime.datetime | None


class MessageItem(BaseModel):
    id: str
    direction: str
    phone: str
    body: str
    status: str
    outcome: str | None
    provider_ref: str | None
    request_code: str | None
    created_at: datetime.datetime


class SimulatedIncoming(RequestModel):
    phone: str = Field(min_length=6, max_length=24)
    text: str = Field(min_length=1, max_length=2000)
    # provider_ref pesan yang dibalas, bila meniru fitur reply
    reply_to_ref: str | None = Field(default=None, max_length=120)


class SimulatedResult(BaseModel):
    reply: str | None
    handled: bool


class GatewayStatus(BaseModel):
    # offline: layanan tidak bisa dihubungi; starting: layanan hidup, QR belum ada;
    # waiting: menunggu QR dipindai; connected: nomor tertaut
    state: Literal["offline", "starting", "waiting", "connected"]
    phone: str | None
    qr_svg: str | None
