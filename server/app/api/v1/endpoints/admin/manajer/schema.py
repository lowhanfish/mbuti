"""Percakapan dengan manajer (kontrak 25)."""

import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.api.v1.common import ApiResponse, RequestModel
from app.services.schedule.rules import ScheduleRule


class MessageRequest(RequestModel):
    text: str = Field(min_length=1, max_length=2000)


class SkillFileRequest(RequestModel):
    filename: str = Field(min_length=4, max_length=160)
    content: str = Field(min_length=1, max_length=30_000)
    note: str = Field(default="", max_length=500)


class ProposalInput(BaseModel):
    key: str
    label: str
    value: str


class ProposalRole(BaseModel):
    name: str
    title: str
    goal: str
    instructions: str


class ProposalStep(BaseModel):
    name: str
    title: str
    agent_id: str | None
    action: Literal["work", "review"]


class ProposalRoutine(BaseModel):
    action: Literal["create", "change", "pause", "resume", "cancel"]
    schedule_id: str | None
    rule: ScheduleRule | None
    rule_text: str
    next: list[str]
    notes: list[str]
    permission: str


class ProposalOption(BaseModel):
    label: str
    description: str = ""


class ProposalInfo(BaseModel):
    # Usulan yang tersimpan sebelum tahap 3 tidak punya tiga bidang ini
    kind: Literal["task", "routine", "choice", "skill", "merge"] = "task"
    # Hanya skill: kalimat yang perlu diperiksa sebelum disetujui
    notes: list[str] = []
    routine: ProposalRoutine | None = None
    options: list[ProposalOption] = []
    status: Literal["pending", "done", "cancelled", "failed"]
    agent_id: str
    agent_name: str
    agent_title: str
    title: str
    brief: str
    app_name: str | None
    inputs: list[ProposalInput]
    # Kosong untuk tugas satu role. Usulan tahap 1 yang tersimpan tidak punya bidang ini
    flow_id: str | None = None
    flow_name: str | None = None
    description: str = ""
    final_approval: bool = False
    new_roles: list[ProposalRole] = []
    steps: list[ProposalStep] = []
    task_id: str | None
    message: str


class MessageItem(BaseModel):
    id: str
    direction: Literal["in", "out"]
    body: str
    proposal: ProposalInfo | None
    # Hanya pada kabar tugas
    link: str | None = None
    link_label: str | None = None
    created_at: datetime.datetime


class Conversation(ApiResponse[list[MessageItem]]):
    # Masih ada pesan yang lebih lama dari yang dikirim
    has_more: bool = False
