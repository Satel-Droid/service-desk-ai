"""Дискретно-событийная имитация (DES) работы service desk: одна реплика смены
с потоком заявок, AI-триажем и операторами; возвращает метрики SLA и ожидания.
"""
from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

from app.simulation.generative_core import generate_ticket_specs
from app.simulation.models import ReplicationResult, SimulationConfig
from app.simulation.triage_emulator import emulate_triage

# Tuned so peak load creates SLA pressure (scientific sensitivity / tornado chart).
CLASS_PARAMS = {
    'desktop': {'sla_slots': 2, 'ai_capacity': 2, 'human_capacity': 3, 'ai_cost': 0.7, 'human_cost': 6.0, 'ai_quality': 0.86},
    'account': {'sla_slots': 2, 'ai_capacity': 2, 'human_capacity': 2, 'ai_cost': 0.5, 'human_cost': 6.0, 'ai_quality': 0.91},
    'network': {'sla_slots': 1, 'ai_capacity': 1, 'human_capacity': 2, 'ai_cost': 0.9, 'human_cost': 8.0, 'ai_quality': 0.63},
    'infra': {'sla_slots': 1, 'ai_capacity': 0, 'human_capacity': 1, 'ai_cost': 1.4, 'human_cost': 8.0, 'ai_quality': 0.54},
}

POLICY_CAPACITY = {
    'greedy': 1.2,
    'conservative': 0.55,
    'hybrid_bpso': 0.9,
}


def run_replication(
    config: SimulationConfig,
    calibration: dict[str, Any],
    *,
    replication_id: int,
) -> ReplicationResult:
    payload = run_replication_detailed(config, calibration, replication_id=replication_id)
    return ReplicationResult(
        replication_id=payload['replication_id'],
        tickets_generated=payload['tickets_generated'],
        sla_violation_rate=payload['sla_violation_rate'],
        avg_wait_slots=payload['avg_wait_slots'],
        backlog_end=payload['backlog_end'],
        misroute_rate=payload['misroute_rate'],
        ai_auto_share=payload['ai_auto_share'],
        human_review_rate=payload['human_review_rate'],
        cost_total=payload['cost_total'],
        triage_accuracy=payload['triage_accuracy'],
    )


def run_replication_detailed(
    config: SimulationConfig,
    calibration: dict[str, Any],
    *,
    replication_id: int,
) -> dict[str, Any]:
    rng = random.Random(config.seed * 1009 + replication_id * 17)
    tickets = generate_ticket_specs(
        horizon_slots=config.horizon_slots,
        arrival_multiplier=config.arrival_multiplier,
        perturbation_profile=config.perturbation_profile,
        seed=config.seed,
        replication_id=replication_id,
    )

    queues: dict[str, list[dict[str, Any]]] = defaultdict(list)
    resolved: list[dict[str, Any]] = []
    cost_total = 0.0
    policy_scale = POLICY_CAPACITY.get(config.planner_policy, 1.0)
    timeline: list[dict[str, Any]] = []

    by_slot: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for ticket in tickets:
        by_slot[int(ticket['slot'])].append(ticket)

    for slot in range(config.horizon_slots):
        for queue in queues.values():
            for item in queue:
                item['age_slots'] += 1

        arrivals_n = 0
        for ticket in by_slot.get(slot, []):
            arrivals_n += 1
            triage = emulate_triage(
                ticket,
                triage_mode=config.triage_mode,
                calibration=calibration,
                verifier_strictness=config.verifier_strictness,
                rng=rng,
            )
            item = {
                **ticket,
                **triage,
                'age_slots': 0,
                'arrival_slot': slot,
            }
            if triage['misrouted']:
                wrong = [c for c in CLASS_PARAMS if c != ticket['ticket_class']]
                item['ticket_class'] = rng.choice(wrong) if wrong else ticket['ticket_class']
            queues[item['ticket_class']].append(item)

        served_ai = 0
        served_human = 0
        for ticket_class, params in CLASS_PARAMS.items():
            queue = queues[ticket_class]
            if not queue:
                continue

            ai_cap = max(0, int(round(params['ai_capacity'] * policy_scale)))
            human_cap = max(0, int(round(params['human_capacity'] * policy_scale)))
            if human_cap == 0 and policy_scale >= 0.8:
                human_cap = 1
            ai_quality = min(0.99, max(0.2, params['ai_quality'] + config.ai_quality_offset))

            auto_candidates = [
                item for item in queue
                if (not item['needs_review']) and item.get('correct') and rng.random() < ai_quality
            ]
            auto_served = auto_candidates[:ai_cap]
            auto_ids = {id(x) for x in auto_served}
            for item in auto_served:
                item['handled_by'] = 'ai'
                item['resolved_slot'] = slot
                cost_total += params['ai_cost']
                resolved.append(item)
                served_ai += 1
            queue = [item for item in queue if id(item) not in auto_ids]

            queue.sort(key=lambda x: -x['age_slots'])
            human_served = queue[:human_cap]
            human_ids = {id(x) for x in human_served}
            for item in human_served:
                item['handled_by'] = 'human'
                item['resolved_slot'] = slot
                cost_total += params['human_cost'] * (1.35 if item.get('misrouted') else 1.0)
                resolved.append(item)
                served_human += 1
            queues[ticket_class] = [item for item in queue if id(item) not in human_ids]
            cost_total += params['human_cost'] * 0.12

        timeline.append(
            {
                'slot': slot,
                'arrivals': arrivals_n,
                'served_ai': served_ai,
                'served_human': served_human,
                'backlog': sum(len(q) for q in queues.values()),
            }
        )

    backlog = [item for q in queues.values() for item in q]
    for item in backlog:
        item['handled_by'] = 'backlog'
        item['resolved_slot'] = None

    all_tickets = resolved + backlog
    n = max(1, len(all_tickets))
    waits: list[float] = []
    sla_viol = 0
    for item in all_tickets:
        sla = CLASS_PARAMS.get(item.get('ticket_class'), CLASS_PARAMS['desktop'])['sla_slots']
        if item.get('resolved_slot') is None:
            wait = float(config.horizon_slots - item.get('arrival_slot', 0))
        else:
            wait = float(max(0, item['resolved_slot'] - item.get('arrival_slot', 0), int(item.get('age_slots') or 0)))
        waits.append(wait)
        if wait > sla:
            sla_viol += 1

    correct_n = sum(1 for item in all_tickets if item.get('correct'))
    review_n = sum(1 for item in all_tickets if item.get('needs_review'))
    misroute_n = sum(1 for item in all_tickets if item.get('misrouted'))
    ai_n = sum(1 for item in resolved if item.get('handled_by') == 'ai')

    return {
        'replication_id': replication_id,
        'tickets_generated': len(all_tickets),
        'sla_violation_rate': sla_viol / n,
        'avg_wait_slots': (sum(waits) / len(waits)) if waits else 0.0,
        'backlog_end': len(backlog),
        'misroute_rate': misroute_n / n,
        'ai_auto_share': ai_n / n,
        'human_review_rate': review_n / n,
        'cost_total': round(cost_total, 3),
        'triage_accuracy': correct_n / n,
        'timeline': timeline,
    }
