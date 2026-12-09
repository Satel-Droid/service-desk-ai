"""Диспетчеризация внутри слота: мощности ресурсов/AI и обслуживание очереди по FIFO."""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from .models import PlannerConfig


def compute_slot_capacities(cfg: PlannerConfig, tensors: Dict[str, np.ndarray], slot: int) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, int]]:
    """Return human capacity, ai capacity, overflow capacity by class for a slot."""
    human_capacity: Dict[str, int] = {cls.id: 0 for cls in cfg.ticket_classes}
    ai_capacity: Dict[str, int] = {cls.id: 0 for cls in cfg.ticket_classes}
    overflow_capacity: Dict[str, int] = {cls.id: 0 for cls in cfg.ticket_classes}

    for r_idx, resource in enumerate(cfg.resources):
        if tensors["x"][r_idx, slot] != 1:
            continue
        assigned = np.where(tensors["y"][r_idx, :, slot] == 1)[0]
        if len(assigned) == 0:
            continue
        c_idx = int(assigned[0])
        class_id = cfg.ticket_classes[c_idx].id
        cap = resource.slot_capacity
        if resource.reserve_only and tensors["b"][slot] == 1:
            cap += cfg.reserve_capacity_bonus
        human_capacity[class_id] += cap

    for c_idx, ticket_class in enumerate(cfg.ticket_classes):
        if tensors["a"][c_idx, slot] == 1:
            ai_capacity[ticket_class.id] = ticket_class.ai_capacity
        if tensors["e"][c_idx, slot] == 1:
            overflow_capacity[ticket_class.id] = cfg.overflow_capacity

    return human_capacity, ai_capacity, overflow_capacity


def allocate_fifo(queue_by_age: List[int], capacity: int) -> Tuple[List[int], List[int]]:
    """Serve oldest items first. Returns updated queue and served counts by age."""
    queue = list(queue_by_age)
    served = [0 for _ in queue]
    remaining = capacity
    for age in range(len(queue) - 1, -1, -1):
        if remaining <= 0:
            break
        take = min(queue[age], remaining)
        if take > 0:
            queue[age] -= take
            served[age] += take
            remaining -= take
    return queue, served
