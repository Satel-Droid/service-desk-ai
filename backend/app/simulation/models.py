"""Dataclass-модели параметров и результатов имитационной модели."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


TICKET_CLASSES = ('desktop', 'account', 'network', 'infra')
TRIAGE_MODES = ('rules_baseline', 'single_agent', 'multi_agent_verifier', 'hybrid_grounded')
PLANNER_POLICIES = ('greedy', 'conservative', 'hybrid_bpso')
PERTURBATION_PROFILES = ('baseline', 'mixed', 'stress')


@dataclass
class SimulationConfig:
    horizon_slots: int = 8
    replications: int = 20
    seed: int = 42
    arrival_multiplier: float = 1.0
    triage_mode: str = 'hybrid_grounded'
    planner_policy: str = 'hybrid_bpso'
    perturbation_profile: str = 'mixed'
    verifier_strictness: float = 1.0
    ai_quality_offset: float = 0.0
    misroute_delay: float = 0.15
    defense_grid: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> 'SimulationConfig':
        data = data or {}
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)


@dataclass
class TicketEvent:
    ticket_id: str
    slot: int
    ticket_class: str
    archetype: str
    perturbation: str
    expected_category: str
    predicted_category: str
    needs_review: bool
    misrouted: bool
    age_slots: int = 0
    resolved_slot: int | None = None
    handled_by: str = ''  # ai | human | backlog


@dataclass
class ReplicationResult:
    replication_id: int
    tickets_generated: int
    sla_violation_rate: float
    avg_wait_slots: float
    backlog_end: int
    misroute_rate: float
    ai_auto_share: float
    human_review_rate: float
    cost_total: float
    triage_accuracy: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SweepCell:
    params: dict[str, Any]
    n_replications: int
    metrics: dict[str, dict[str, float]]  # metric -> {mean, ci95_low, ci95_high, std}
    replications: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            'params': self.params,
            'n_replications': self.n_replications,
            'metrics': self.metrics,
            'replications': self.replications,
        }
