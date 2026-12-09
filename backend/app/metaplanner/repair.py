"""Ремонт плана: приводит произвольный бинарный вектор к допустимому плану
(совместимость навыков, резерв только в режиме резерва, минимальная доля ручной проверки).
Использует ГСЧ, поэтому повторная оценка одного плана может немного отличаться.
"""
from __future__ import annotations

from typing import Dict

import numpy as np

from .models import PlannerConfig


def repair_plan(cfg: PlannerConfig, tensors: Dict[str, np.ndarray], rng: np.random.Generator | None = None) -> Dict[str, np.ndarray]:
    rng = rng or np.random.default_rng(0)
    x = tensors["x"].copy()
    y = tensors["y"].copy()
    a = tensors["a"].copy()
    e = tensors["e"].copy()
    b = tensors["b"].copy()

    r_count, c_count, t_count = cfg.num_resources, cfg.num_classes, cfg.num_slots

    # Resource to class compatibility and single-role constraint.
    for r_idx, resource in enumerate(cfg.resources):
        allowed_class_indices = {c_idx for c_idx, c in enumerate(cfg.ticket_classes) if set(resource.skill_groups) & set(c.compatible_skills)}
        for t in range(t_count):
            assigned = []
            for c_idx in range(c_count):
                if c_idx not in allowed_class_indices:
                    y[r_idx, c_idx, t] = 0
                elif y[r_idx, c_idx, t] == 1:
                    assigned.append(c_idx)
            if len(assigned) > 1:
                keep = rng.choice(assigned)
                for c_idx in assigned:
                    y[r_idx, c_idx, t] = 1 if c_idx == keep else 0
            x[r_idx, t] = 1 if y[r_idx, :, t].any() else x[r_idx, t]
            if x[r_idx, t] == 0:
                y[r_idx, :, t] = 0
            if resource.reserve_only and b[t] == 0:
                x[r_idx, t] = 0
                y[r_idx, :, t] = 0

    # AI and overflow feasibility.
    for c_idx, ticket_class in enumerate(cfg.ticket_classes):
        if ticket_class.ai_quality <= 0.0 or ticket_class.ai_capacity <= 0:
            a[c_idx, :] = 0
        if ticket_class.ai_quality < 0.55:
            a[c_idx, :] = 0
        if ticket_class.min_human_review_share >= 1.0:
            a[c_idx, :] = 0
        if ticket_class.overflow_cost_per_ticket <= 0:
            e[c_idx, :] = 0

    # Activate minimum human presence for critical AI-enabled classes.
    for c_idx, ticket_class in enumerate(cfg.ticket_classes):
        for t in range(t_count):
            if a[c_idx, t] == 1:
                has_human = y[:, c_idx, t].sum() > 0
                if not has_human:
                    candidates = []
                    for r_idx, resource in enumerate(cfg.resources):
                        if set(resource.skill_groups) & set(ticket_class.compatible_skills):
                            candidates.append(r_idx)
                    if candidates:
                        chosen = int(candidates[0])
                        x[chosen, t] = 1
                        y[chosen, :, t] = 0
                        y[chosen, c_idx, t] = 1
                    else:
                        a[c_idx, t] = 0

    # Normalize binaries.
    tensors["x"] = (x > 0).astype(np.int8)
    tensors["y"] = (y > 0).astype(np.int8)
    tensors["a"] = (a > 0).astype(np.int8)
    tensors["e"] = (e > 0).astype(np.int8)
    tensors["b"] = (b > 0).astype(np.int8)
    return tensors
