"""Percakapan dengan manajer (kontrak 25)."""

import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.api.v1.common import RequestModel


class MessageRequest(RequestModel):
    text: str = Field(min_length=1, max_length=2000)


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


class ProposalInfo(BaseModel):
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
    created_at: datetime.datetime
