"""Загрузка и валидация YAML-конфига сценарного планировщика в ``PlannerConfig``."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml

from .models import BPSOConfig, PlannerConfig, Resource, ScenarioSpec, TicketClass, Weights


def load_config(path: str | Path) -> PlannerConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return load_config_data(raw)


def load_config_data(raw: Dict[str, Any]) -> PlannerConfig:
    resources = [Resource(**item) for item in raw["resources"]]
    ticket_classes = [TicketClass(**item) for item in raw["ticket_classes"]]
    scenarios = [ScenarioSpec(**item) for item in raw["scenarios"]]
    weights = Weights(**raw.get("weights", {}))
    bpso = BPSOConfig(**raw.get("bpso", {}))
    return PlannerConfig(
        slot_labels=raw["slot_labels"],
        resources=resources,
        ticket_classes=ticket_classes,
        scenarios=scenarios,
        weights=weights,
        risk_alpha=raw.get("risk_alpha", 0.9),
        lambda_cvar=raw.get("lambda_cvar", 0.35),
        reserve_capacity_bonus=raw.get("reserve_capacity_bonus", 6),
        overflow_capacity=raw.get("overflow_capacity", 8),
        backlog_age_cap=raw.get("backlog_age_cap", 64),
        bpso=bpso,
    )
