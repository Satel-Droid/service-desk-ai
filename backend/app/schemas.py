"""Pydantic-схемы тел запросов REST API (валидация входных данных → HTTP 422)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=3, max_length=120)


class TicketIntakeBase(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    reporter: str = Field(min_length=2, max_length=120)
    department: str = Field(min_length=2, max_length=120)
    impacted_users: int = Field(ge=1, le=10000, default=1)
    asset_id: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=160)
    source_channel: str | None = Field(default=None, max_length=60)


class TicketCreate(TicketIntakeBase):
    # Контур: учётка «Оператор» выбранной сервисной поддержки (выпадающий список «Сервисная поддержка»)
    service_operator_id: int | None = Field(default=None, ge=1)


class TicketPreviewRequest(TicketIntakeBase):
    pass


class TicketDecision(BaseModel):
    decision: str = Field(pattern='^(accept|edit|reject)$')
    category: str | None = Field(default=None, min_length=3, max_length=120)
    priority: str | None = Field(default=None, min_length=3, max_length=40)
    assigned_group: str | None = Field(default=None, min_length=3, max_length=120)
    next_step: str | None = Field(default=None, min_length=3, max_length=500)
    assignee: str | None = Field(default=None, min_length=2, max_length=120)
    reason: str | None = Field(default=None, min_length=3, max_length=500)
    status: str | None = Field(default=None, pattern='^(new|triaged|in_progress|resolved|closed)$')


class TicketCommentCreate(BaseModel):
    body: str = Field(min_length=2, max_length=3000)
    visibility: str = Field(default='internal', pattern='^(internal|public)$')


class TicketUpdateStatus(BaseModel):
    status: str = Field(pattern='^(new|triaged|in_progress|resolved|closed)$')


class TicketFieldsApply(BaseModel):
    """Operator-reviewed fields from OCR/voice convert panel."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    reporter: str | None = Field(default=None, min_length=2, max_length=120)
    department: str | None = Field(default=None, min_length=2, max_length=120)
    impacted_users: int | None = Field(default=None, ge=1, le=10000)
    asset_id: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=160)
    source_channel: str | None = Field(default=None, max_length=60)
    run_analyze: bool = False


class TriagePolicySettingsUpdate(BaseModel):
    auto_accept_threshold: float = Field(ge=0.5, le=0.99)
    low_data_min_description_chars: int = Field(ge=10, le=500)
    mandatory_review_categories: list[str] = Field(default_factory=list)
    mandatory_review_priorities: list[str] = Field(default_factory=list)


class MetaPlannerRunRequest(BaseModel):
    config: dict | None = None
    persist: bool = True


class SimulationRunRequest(BaseModel):
    horizon_slots: int = Field(default=8, ge=1, le=24)
    replications: int = Field(default=20, ge=1, le=100)
    seed: int = Field(default=42, ge=0, le=10_000_000)
    arrival_multiplier: float = Field(default=1.0, ge=0.2, le=3.0)
    triage_mode: str = Field(default='hybrid_grounded', max_length=64)
    planner_policy: str = Field(default='hybrid_bpso', max_length=64)
    perturbation_profile: str = Field(default='mixed', max_length=32)
    verifier_strictness: float = Field(default=1.0, ge=0.5, le=2.0)
    ai_quality_offset: float = Field(default=0.0, ge=-0.3, le=0.3)
    defense_grid: bool = True


class KnowledgeSourceUpsertRequest(BaseModel):
    slug: str | None = Field(default=None, min_length=3, max_length=120)
    title: str = Field(min_length=3, max_length=200)
    source_kind: str = Field(pattern='^(seed|upload|url|rf_law_registry)$')
    base_url: str | None = Field(default=None, max_length=500)
    trust_level: str | None = Field(default=None, max_length=60)
    allowed_path_prefixes: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    is_enabled: bool = True
    is_public: bool = False


class KnowledgeUrlIngestRequest(BaseModel):
    url: str = Field(min_length=10, max_length=1000)
    category_slug: str | None = Field(default=None, min_length=3, max_length=120)
    visibility: str = Field(default='public', pattern='^(internal|public)$')
    source_slug: str | None = Field(default=None, min_length=3, max_length=120)
    tags: list[str] = Field(default_factory=list)


class KnowledgeSourceSyncRequest(BaseModel):
    discover_limit: int = Field(default=6, ge=1, le=20)
    max_documents: int = Field(default=10, ge=1, le=30)


class KnowledgeDialogRequest(BaseModel):
    question: str = Field(min_length=3, max_length=3000)
    ticket_id: int | None = Field(default=None, ge=1)
    source_slug: str | None = Field(default=None, min_length=3, max_length=120)
    category_slug: str | None = Field(default=None, min_length=3, max_length=120)
    visibility: str = Field(default='internal', pattern='^(internal|public)$')
    limit: int = Field(default=6, ge=1, le=12)


# ── User management schemas ───────────────────────────────────────────────────

VALID_ROLES = '^(requester|operator|admin)$'


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=120)
    full_name: str = Field(min_length=2, max_length=120)
    role: str = Field(pattern=VALID_ROLES)
    is_total_operator: bool = False
    operator_ids: list[int] | None = None


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50)
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    role: str | None = Field(default=None, pattern=VALID_ROLES)
    password: str | None = Field(default=None, min_length=6, max_length=120)
    is_total_operator: bool | None = None
    operator_ids: list[int] | None = None


class RequesterOperatorBindingsUpdate(BaseModel):
    operator_ids: list[int] = Field(default_factory=list)
