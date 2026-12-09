"""Оценка плана: имитация смены по всем сценариям нагрузки и расчёт критерия.

Для каждого сценария считаются нарушения SLA, ожидание, бэклог, стоимость, дисбаланс,
переключения и риск AI; взвешенная сумма даёт целевую функцию сценария. Итоговый
критерий: ``F_total = E[F] + λ·CVaR_α(F)`` (среднее по вероятностям сценариев плюс
штраф за «хвост» худших сценариев). Чем меньше F_total, тем лучше план.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List, Tuple

import numpy as np

from .dispatch import allocate_fifo, compute_slot_capacities
from .encoding import PlanCodec
from .models import MetricBundle, PlannerConfig, ScenarioMetrics
from .repair import repair_plan


def _shift_ages(queue_by_age: List[int]) -> List[int]:
    shifted = [0 for _ in queue_by_age]
    for age in range(len(queue_by_age) - 1, 0, -1):
        shifted[age] = queue_by_age[age - 1]
    shifted[0] = 0
    return shifted


def _variance_safe(values: List[float]) -> float:
    if not values:
        return 0.0
    arr = np.array(values, dtype=float)
    if arr.size <= 1:
        return 0.0
    return float(np.var(arr))


def _scenario_objective(cfg: PlannerConfig, metrics: Dict[str, float]) -> float:
    w = cfg.weights
    return (
        w.sla_viol * metrics["sla_viol"]
        + w.wait * metrics["avg_wait"]
        + w.backlog * metrics["backlog"]
        + w.cost * metrics["cost"]
        + w.imbalance * metrics["imbalance"]
        + w.switch * metrics["switch"]
        + w.ai_risk * metrics["ai_risk"]
    )


# Декодирует вектор → ремонтирует план → считает метрики по каждому сценарию → F_total.
def evaluate_vector(cfg: PlannerConfig, vector: np.ndarray, codec: PlanCodec, rng: np.random.Generator | None = None) -> Tuple[MetricBundle, List[ScenarioMetrics], Dict[str, np.ndarray]]:
    rng = rng or np.random.default_rng(cfg.bpso.seed)
    tensors = repair_plan(cfg, codec.decode(vector), rng=rng)
    scenario_results: List[ScenarioMetrics] = []

    class_ids = [c.id for c in cfg.ticket_classes]

    for scenario in cfg.scenarios:
        queues = {cls.id: [0 for _ in range(cfg.backlog_age_cap)] for cls in cfg.ticket_classes}
        total_wait = 0
        served_count = 0
        wait_samples: List[int] = []
        sla_viol = 0
        ai_risk_total = 0.0
        cost_total = 0.0
        imbalance_samples: List[float] = []
        switch_count = 0.0
        prev_assignments = [None for _ in cfg.resources]

        arrivals_by_class = scenario.arrivals_by_class

        for slot in range(cfg.num_slots):
            for cls_id in class_ids:
                arrivals = arrivals_by_class[cls_id][slot]
                queues[cls_id][0] += int(arrivals)

            human_capacity, ai_capacity, overflow_capacity = compute_slot_capacities(cfg, tensors, slot)

            slot_loads = []
            for r_idx, resource in enumerate(cfg.resources):
                if tensors["x"][r_idx, slot] != 1:
                    prev_assignments[r_idx] = None
                    continue
                assigned = np.where(tensors["y"][r_idx, :, slot] == 1)[0]
                current = int(assigned[0]) if len(assigned) else None
                if prev_assignments[r_idx] is not None and current is not None and prev_assignments[r_idx] != current:
                    switch_count += resource.switch_penalty
                prev_assignments[r_idx] = current
                if current is not None:
                    slot_loads.append(resource.slot_capacity)
                    cost_total += resource.slot_cost

            imbalance_samples.append(_variance_safe(slot_loads))
            if tensors["b"][slot] == 1:
                cost_total += 3.0

            for c_idx, ticket_class in enumerate(cfg.ticket_classes):
                cls_id = ticket_class.id
                human_cap = human_capacity[cls_id]
                ai_cap = ai_capacity[cls_id]
                overflow_cap = overflow_capacity[cls_id]
                queue = queues[cls_id]

                # Human review reserve for risky classes.
                if ai_cap > 0 and ticket_class.min_human_review_share > 0:
                    queued = sum(queue)
                    minimum_human = int(np.ceil(min(ticket_class.min_human_review_share * queued, max(queued, 1))))
                    human_cap = max(human_cap, minimum_human)

                queue, human_served = allocate_fifo(queue, human_cap)
                human_done = sum(human_served)
                served_count += human_done
                for age, count in enumerate(human_served):
                    if count:
                        total_wait += age * count
                        wait_samples.extend([age] * count)

                queue, ai_served = allocate_fifo(queue, ai_cap)
                ai_done = sum(ai_served)
                served_count += ai_done
                cost_total += ai_done * ticket_class.ai_cost_per_ticket
                ai_risk_total += ai_done * max(0.0, 1.0 - ticket_class.ai_quality) * ticket_class.criticality_weight
                for age, count in enumerate(ai_served):
                    if count:
                        total_wait += age * count
                        wait_samples.extend([age] * count)

                queue, overflow_served = allocate_fifo(queue, overflow_cap)
                overflow_done = sum(overflow_served)
                served_count += overflow_done
                cost_total += overflow_done * ticket_class.overflow_cost_per_ticket
                for age, count in enumerate(overflow_served):
                    if count:
                        total_wait += age * count
                        wait_samples.extend([age] * count)

                queues[cls_id] = _shift_ages(queue)
                for age, count in enumerate(queues[cls_id]):
                    if age > ticket_class.sla_slots:
                        sla_viol += count

        backlog = int(sum(sum(q) for q in queues.values()))
        avg_wait = float(total_wait / served_count) if served_count else float(cfg.num_slots)
        p95_wait = float(np.percentile(wait_samples, 95)) if wait_samples else float(cfg.num_slots)
        imbalance = float(np.mean(imbalance_samples)) if imbalance_samples else 0.0
        metrics = {
            "sla_viol": float(sla_viol),
            "avg_wait": avg_wait,
            "backlog": float(backlog),
            "cost": float(cost_total),
            "imbalance": imbalance,
            "switch": float(switch_count),
            "ai_risk": float(ai_risk_total),
        }
        objective = _scenario_objective(cfg, metrics)
        scenario_results.append(
            ScenarioMetrics(
                scenario_id=scenario.id,
                objective=objective,
                sla_viol=float(sla_viol),
                avg_wait=avg_wait,
                p95_wait=p95_wait,
                backlog=backlog,
                cost=float(cost_total),
                imbalance=imbalance,
                switch=float(switch_count),
                ai_risk=float(ai_risk_total),
                served=int(served_count),
            )
        )

    objectives = np.array([s.objective for s in scenario_results], dtype=float)
    probs = np.array([s.probability for s in cfg.scenarios], dtype=float)
    probs = probs / probs.sum()
    mean_obj = float(np.dot(probs, objectives))
    alpha = cfg.risk_alpha
    threshold = float(np.quantile(objectives, alpha))
    tail = objectives[objectives >= threshold]
    cvar = float(tail.mean()) if tail.size else threshold
    total_obj = mean_obj + cfg.lambda_cvar * cvar

    def weighted_mean(attr: str) -> float:
        values = np.array([getattr(s, attr) for s in scenario_results], dtype=float)
        return float(np.dot(probs, values))

    bundle = MetricBundle(
        objective_mean=mean_obj,
        objective_cvar=cvar,
        objective_total=total_obj,
        sla_viol=weighted_mean("sla_viol"),
        avg_wait=weighted_mean("avg_wait"),
        p95_wait=weighted_mean("p95_wait"),
        backlog=weighted_mean("backlog"),
        cost=weighted_mean("cost"),
        imbalance=weighted_mean("imbalance"),
        switch=weighted_mean("switch"),
        ai_risk=weighted_mean("ai_risk"),
        served=weighted_mean("served"),
    )
    return bundle, scenario_results, tensors
