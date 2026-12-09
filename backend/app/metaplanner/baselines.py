"""Базовые стратегии для сравнения с BPSO: «жадная» (greedy) и «консервативная»
(conservative). Их векторы также служат начальными частицами роя.
"""
from __future__ import annotations

from typing import Dict

import numpy as np

from .encoding import PlanCodec
from .models import PlannerConfig
from .repair import repair_plan


def build_greedy_vector(cfg: PlannerConfig, codec: PlanCodec) -> np.ndarray:
    tensors = codec.decode(np.zeros(codec.total_size, dtype=np.int8))

    avg_arrivals = {
        cls.id: [
            int(round(sum(s.arrivals_by_class[cls.id][t] * s.probability for s in cfg.scenarios) / sum(s.probability for s in cfg.scenarios)))
            for t in range(cfg.num_slots)
        ]
        for cls in cfg.ticket_classes
    }

    for t in range(cfg.num_slots):
        demand_order = sorted(cfg.ticket_classes, key=lambda c: avg_arrivals[c.id][t] * c.criticality_weight, reverse=True)
        for c_idx, ticket_class in enumerate(cfg.ticket_classes):
            if ticket_class.ai_quality >= 0.8 and avg_arrivals[ticket_class.id][t] >= ticket_class.ai_capacity:
                tensors["a"][c_idx, t] = 1
            if avg_arrivals[ticket_class.id][t] > ticket_class.ai_capacity + 6:
                tensors["e"][c_idx, t] = 1

        used_resources = set()
        for ticket_class in demand_order:
            c_idx = cfg.class_index[ticket_class.id]
            need = max(1, avg_arrivals[ticket_class.id][t] // max(1, ticket_class.ai_capacity + 4))
            compatible = [
                idx for idx, r in enumerate(cfg.resources)
                if idx not in used_resources and set(r.skill_groups) & set(ticket_class.compatible_skills) and not r.reserve_only
            ]
            for r_idx in compatible[:need]:
                tensors["x"][r_idx, t] = 1
                tensors["y"][r_idx, c_idx, t] = 1
                used_resources.add(r_idx)
        if len(used_resources) >= max(1, cfg.num_resources - 1):
            tensors["b"][t] = 1
            reserve_candidates = [idx for idx, r in enumerate(cfg.resources) if r.reserve_only]
            if reserve_candidates and demand_order:
                r_idx = reserve_candidates[0]
                c_idx = cfg.class_index[demand_order[0].id]
                tensors["x"][r_idx, t] = 1
                tensors["y"][r_idx, c_idx, t] = 1

    tensors = repair_plan(cfg, tensors)
    return codec.encode(tensors)


def build_conservative_vector(cfg: PlannerConfig, codec: PlanCodec) -> np.ndarray:
    tensors = codec.decode(np.zeros(codec.total_size, dtype=np.int8))
    for t in range(cfg.num_slots):
        critical_first = sorted(cfg.ticket_classes, key=lambda c: c.criticality_weight, reverse=True)
        for idx, resource in enumerate(cfg.resources):
            if resource.reserve_only:
                continue
            for ticket_class in critical_first:
                if set(resource.skill_groups) & set(ticket_class.compatible_skills):
                    c_idx = cfg.class_index[ticket_class.id]
                    tensors["x"][idx, t] = 1
                    tensors["y"][idx, c_idx, t] = 1
                    break
    tensors = repair_plan(cfg, tensors)
    return codec.encode(tensors)
