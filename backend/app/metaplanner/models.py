"""Dataclass-модели MetaPlanner: ресурсы, классы заявок, веса критерия, сценарии,
параметры BPSO, итоговые метрики и результат оптимизации.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional


@dataclass
class Resource:
    id: str
    name: str
    skill_groups: List[str]
    slot_capacity: int
    slot_cost: float
    switch_penalty: float = 1.0
    reserve_only: bool = False


@dataclass
class TicketClass:
    id: str
    name: str
    compatible_skills: List[str]
    sla_slots: int
    ai_capacity: int
    ai_quality: float
    ai_cost_per_ticket: float
    overflow_cost_per_ticket: float
    min_human_review_share: float = 0.0
    criticality_weight: float = 1.0


@dataclass
class Weights:
    sla_viol: float = 10.0
    wait: float = 2.0
    backlog: float = 1.5
    cost: float = 1.0
    imbalance: float = 1.2
    switch: float = 0.8
    ai_risk: float = 3.0


@dataclass
class ScenarioSpec:
    id: str
    probability: float
    arrivals_by_class: Dict[str, List[int]]


@dataclass
class BPSOConfig:
    particles: int = 24
    iterations: int = 50
    inertia: float = 0.72
    c1: float = 1.65
    c2: float = 1.65
    seed: int = 42
    local_search_steps: int = 12


@dataclass
class PlannerConfig:
    slot_labels: List[str]
    resources: List[Resource]
    ticket_classes: List[TicketClass]
    scenarios: List[ScenarioSpec]
    weights: Weights = field(default_factory=Weights)
    risk_alpha: float = 0.9
    lambda_cvar: float = 0.35
    reserve_capacity_bonus: int = 6
    overflow_capacity: int = 8
    backlog_age_cap: int = 64
    bpso: BPSOConfig = field(default_factory=BPSOConfig)

    @property
    def num_slots(self) -> int:
        return len(self.slot_labels)

    @property
    def num_resources(self) -> int:
        return len(self.resources)

    @property
    def num_classes(self) -> int:
        return len(self.ticket_classes)

    @property
    def class_index(self) -> Dict[str, int]:
        return {c.id: idx for idx, c in enumerate(self.ticket_classes)}

    @property
    def resource_index(self) -> Dict[str, int]:
        return {r.id: idx for idx, r in enumerate(self.resources)}

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MetricBundle:
    objective_mean: float
    objective_cvar: float
    objective_total: float
    sla_viol: float
    avg_wait: float
    p95_wait: float
    backlog: float
    cost: float
    imbalance: float
    switch: float
    ai_risk: float
    served: float
    dropped: float = 0.0


@dataclass
class ScenarioMetrics:
    scenario_id: str
    objective: float
    sla_viol: float
    avg_wait: float
    p95_wait: float
    backlog: int
    cost: float
    imbalance: float
    switch: float
    ai_risk: float
    served: int


@dataclass
class PlannerResult:
    best_vector: List[int]
    best_metrics: MetricBundle
    scenario_metrics: List[ScenarioMetrics]
    readable_plan: str
    metadata: Optional[dict] = None
