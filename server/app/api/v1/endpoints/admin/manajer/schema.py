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


class ProposalInfo(BaseModel):
    status: Literal["pending", "done", "cancelled", "failed"]
    agent_id: str
    agent_name: str
    agent_title: str
    title: str
    brief: str
    app_name: str | None
    inputs: list[ProposalInput]
    task_id: str | None
    message: str


class MessageItem(BaseModel):
    id: str
    direction: Literal["in", "out"]
    body: str
    proposal: ProposalInfo | None
    created_at: datetime.datetime
