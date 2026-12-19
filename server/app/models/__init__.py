"""Model SQLAlchemy. Setiap model baru diimpor di sini agar terbaca Alembic."""

from app.models.agent import (
    Agent,
    AgentFormationMessage,
    AgentRelation,
    AgentRevision,
    AgentSkill,
    FlowHuman,
    FlowPosition,
    SkillProposal,
    ToolRequest,
    UploadedSkill,
)
from app.models.akuntabilitas import (
    ApprovalRecord,
    DownloadLog,
    ResponsibilityAck,
    WaDelegation,
    WaMessage,
    WaNumber,
    WaRequest,
    WaRoleSetting,
)
from app.models.audit import AuditLog
from app.models.auth import AuthToken, RefreshSession, User, UserTwoFactor
from app.models.biaya import LlmCall, OrganizationSettings
from app.models.brankas import VaultAccessLog, VaultAccount
from app.models.browser import (
    AppFile,
    AppNote,
    AppPath,
    BrowserRun,
    BrowserRunEvent,
)
from app.models.jadwal import CalendarDay, MemberLeave, Schedule, ScheduleRun, WorkShift
from app.models.manajer import ManagerFlow, ManagerMessage
from app.models.organisasi import Membership, Organization, Unit
from app.models.pengetahuan import (
    Document,
    DocumentChunk,
    DocumentSection,
    DocumentVersion,
    KnowledgeProposal,
)
from app.models.surat import (
    LetterFormat,
    Letterhead,
    LetterNumber,
    LetterRegister,
    LetterSample,
    ResultDocument,
)
from app.models.tugas import Approval, Citation, Task, TaskAttachment, TaskEvent, TaskStep

__all__ = [
    "Agent",
    "AgentFormationMessage",
    "AgentRelation",
    "AppFile",
    "AppNote",
    "AppPath",
    "AgentRevision",
    "AgentSkill",
    "Approval",
    "ApprovalRecord",
    "DownloadLog",
    "ResponsibilityAck",
    "WaDelegation",
    "WaMessage",
    "WaNumber",
    "WaRequest",
    "WaRoleSetting",
    "AuditLog",
    "AuthToken",
    "BrowserRun",
    "BrowserRunEvent",
    "CalendarDay",
    "Citation",
    "Document",
    "DocumentChunk",
    "DocumentSection",
    "DocumentVersion",
    "KnowledgeProposal",
    "LlmCall",
    "LetterFormat",
    "LetterNumber",
    "LetterRegister",
    "LetterSample",
    "Letterhead",
    "ResultDocument",
    "ManagerFlow",
    "ManagerMessage",
    "MemberLeave",
    "FlowHuman",
    "FlowPosition",
    "Membership",
    "Organization",
    "OrganizationSettings",
    "RefreshSession",
    "Schedule",
    "ScheduleRun",
    "Task",
    "TaskAttachment",
    "TaskEvent",
    "TaskStep",
    "SkillProposal",
    "ToolRequest",
    "UploadedSkill",
    "Unit",
    "User",
    "UserTwoFactor",
    "VaultAccessLog",
    "VaultAccount",
    "WorkShift",
]
