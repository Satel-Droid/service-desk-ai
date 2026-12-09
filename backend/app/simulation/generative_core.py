"""Генератор потока заявок для имитационной модели (интенсивности по часам и классам)."""
from __future__ import annotations

import random
from typing import Any

from app.simulation.models import TICKET_CLASSES

# Map research archetypes / categories loosely to operational classes
CLASS_WEIGHTS = {
    'desktop': 0.32,
    'account': 0.22,
    'network': 0.28,
    'infra': 0.18,
}

PERTURBATION_PROFILES = {
    'baseline': {
        'baseline': 0.7,
        'grammar_errors': 0.05,
        'language_mix': 0.05,
        'vague_request': 0.05,
        'non_addressed': 0.05,
        'attachment_image_printed': 0.03,
        'attachment_image_handwritten': 0.02,
        'attachment_voice': 0.03,
        'out_of_kb': 0.02,
    },
    'mixed': {
        'baseline': 0.25,
        'grammar_errors': 0.12,
        'language_mix': 0.1,
        'vague_request': 0.12,
        'non_addressed': 0.08,
        'attachment_image_printed': 0.1,
        'attachment_image_handwritten': 0.08,
        'attachment_voice': 0.08,
        'out_of_kb': 0.07,
    },
    'stress': {
        'baseline': 0.08,
        'grammar_errors': 0.14,
        'language_mix': 0.12,
        'vague_request': 0.16,
        'non_addressed': 0.1,
        'attachment_image_printed': 0.12,
        'attachment_image_handwritten': 0.1,
        'attachment_voice': 0.1,
        'out_of_kb': 0.08,
    },
}

# Base arrivals per slot and class (calibrated-ish to metaplanner day)
BASE_ARRIVALS = {
    0: {'desktop': 4, 'account': 2, 'network': 2, 'infra': 1},
    1: {'desktop': 6, 'account': 3, 'network': 3, 'infra': 1},
    2: {'desktop': 7, 'account': 3, 'network': 4, 'infra': 2},
    3: {'desktop': 5, 'account': 3, 'network': 3, 'infra': 1},
    4: {'desktop': 3, 'account': 2, 'network': 2, 'infra': 1},
    5: {'desktop': 5, 'account': 3, 'network': 3, 'infra': 1},
    6: {'desktop': 6, 'account': 3, 'network': 4, 'infra': 2},
    7: {'desktop': 4, 'account': 2, 'network': 2, 'infra': 1},
}

CATEGORY_BY_CLASS = {
    'desktop': 'Рабочее место',
    'account': 'Учётные записи',
    'network': 'Сетевая инфраструктура',
    'infra': 'Прикладные системы',
}


def _sample_weighted(rng: random.Random, weights: dict[str, float]) -> str:
    keys = list(weights.keys())
    values = [max(0.0, float(weights[k])) for k in keys]
    total = sum(values) or 1.0
    pick = rng.random() * total
    acc = 0.0
    for key, weight in zip(keys, values):
        acc += weight
        if pick <= acc:
            return key
    return keys[-1]


def sample_arrivals(
    slot: int,
    *,
    arrival_multiplier: float,
    rng: random.Random,
) -> dict[str, int]:
    base = BASE_ARRIVALS.get(slot % 8, BASE_ARRIVALS[0])
    result: dict[str, int] = {}
    for ticket_class, lam in base.items():
        mean = max(0.1, lam * arrival_multiplier)
        # Poisson via numpy-free method (Knuth for small lambda)
        L = pow(2.718281828, -mean)
        k = 0
        p = 1.0
        while p > L:
            k += 1
            p *= rng.random()
        result[ticket_class] = max(0, k - 1)
    return result


def generate_ticket_specs(
    *,
    horizon_slots: int,
    arrival_multiplier: float,
    perturbation_profile: str,
    seed: int,
    replication_id: int,
) -> list[dict[str, Any]]:
    rng = random.Random(seed * 10007 + replication_id * 97)
    profile = PERTURBATION_PROFILES.get(perturbation_profile, PERTURBATION_PROFILES['mixed'])
    tickets: list[dict[str, Any]] = []
    counter = 0
    for slot in range(horizon_slots):
        arrivals = sample_arrivals(slot, arrival_multiplier=arrival_multiplier, rng=rng)
        for ticket_class, count in arrivals.items():
            for _ in range(count):
                counter += 1
                pert = _sample_weighted(rng, profile)
                tickets.append(
                    {
                        'ticket_id': f'r{replication_id}_s{slot}_{ticket_class}_{counter}',
                        'slot': slot,
                        'ticket_class': ticket_class if ticket_class in TICKET_CLASSES else 'desktop',
                        'archetype': ticket_class,
                        'perturbation': pert,
                        'expected_category': CATEGORY_BY_CLASS.get(ticket_class, 'Рабочее место'),
                    }
                )
    return tickets
