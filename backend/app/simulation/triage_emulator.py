"""Эмуляция ошибок AI-триажа в имитации по откалиброванным вероятностям."""
from __future__ import annotations

import random
from typing import Any


def emulate_triage(
    ticket: dict[str, Any],
    *,
    triage_mode: str,
    calibration: dict[str, Any],
    verifier_strictness: float,
    rng: random.Random,
) -> dict[str, Any]:
    modes = calibration.get('modes') or {}
    mode_cfg = modes.get(triage_mode) or modes.get('hybrid_grounded') or {}
    by_pert = mode_cfg.get('by_perturbation') or {}
    pert_cfg = by_pert.get(ticket.get('perturbation') or 'baseline') or {}
    accuracy = float(pert_cfg.get('accuracy', mode_cfg.get('accuracy', 0.75)))
    review_rate = float(pert_cfg.get('review_rate', mode_cfg.get('review_rate', 0.4)))
    review_rate = min(0.95, max(0.05, review_rate * max(0.5, verifier_strictness)))

    expected = ticket.get('expected_category') or 'Рабочее место'
    correct = rng.random() < accuracy
    if correct:
        predicted = expected
    else:
        error_mass = mode_cfg.get('error_mass') or {expected: 1.0}
        # sample wrong label
        candidates = [k for k in error_mass if k != expected]
        if not candidates:
            candidates = list(error_mass.keys()) or ['Рабочее место']
        weights = {k: float(error_mass.get(k, 0.1)) for k in candidates}
        total = sum(weights.values()) or 1.0
        pick = rng.random() * total
        acc = 0.0
        predicted = candidates[0]
        for key, weight in weights.items():
            acc += weight
            if pick <= acc:
                predicted = key
                break

    needs_review = rng.random() < review_rate
    misrouted = (not correct) and (not needs_review) and rng.random() < 0.55
    return {
        'predicted_category': predicted,
        'needs_review': needs_review,
        'misrouted': misrouted,
        'correct': correct,
    }
