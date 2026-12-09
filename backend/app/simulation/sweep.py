"""Параметрический sweep имитационной модели: сетка параметров, реплики,
среднее ± ДИ95 и ранжирование чувствительности (tornado).
"""
from __future__ import annotations

import math
import statistics
from typing import Any

from app.simulation.engine import run_replication
from app.simulation.models import SimulationConfig, SweepCell


METRIC_KEYS = (
    'sla_violation_rate',
    'avg_wait_slots',
    'backlog_end',
    'misroute_rate',
    'ai_auto_share',
    'human_review_rate',
    'cost_total',
    'triage_accuracy',
)


def _ci95(values: list[float]) -> dict[str, float]:
    if not values:
        return {'mean': 0.0, 'std': 0.0, 'ci95_low': 0.0, 'ci95_high': 0.0}
    mean = statistics.fmean(values)
    if len(values) == 1:
        return {'mean': mean, 'std': 0.0, 'ci95_low': mean, 'ci95_high': mean}
    std = statistics.stdev(values)
    # normal approx
    half = 1.96 * std / math.sqrt(len(values))
    return {
        'mean': round(mean, 6),
        'std': round(std, 6),
        'ci95_low': round(mean - half, 6),
        'ci95_high': round(mean + half, 6),
    }


def aggregate_replications(results: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    metrics: dict[str, dict[str, float]] = {}
    for key in METRIC_KEYS:
        values = [float(item.get(key, 0.0)) for item in results]
        metrics[key] = _ci95(values)
    return metrics


def run_cell(
    base: SimulationConfig,
    params: dict[str, Any],
    calibration: dict[str, Any],
) -> SweepCell:
    cfg = SimulationConfig.from_dict({**base.to_dict(), **params})
    replications = []
    for rid in range(cfg.replications):
        result = run_replication(cfg, calibration, replication_id=rid)
        replications.append(result.to_dict())
    metrics = aggregate_replications(replications)
    return SweepCell(
        params={
            'arrival_multiplier': cfg.arrival_multiplier,
            'triage_mode': cfg.triage_mode,
            'planner_policy': cfg.planner_policy,
            'perturbation_profile': cfg.perturbation_profile,
            'replications': cfg.replications,
            'seed': cfg.seed,
        },
        n_replications=cfg.replications,
        metrics=metrics,
        replications=replications,
    )


def defense_grid_params() -> list[dict[str, Any]]:
    """Small grid for interactive defense demo."""
    grid = []
    for lam in (0.8, 1.2):
        for mode in ('rules_baseline', 'hybrid_grounded'):
            for policy in ('greedy', 'hybrid_bpso'):
                for pert in ('baseline', 'stress'):
                    grid.append(
                        {
                            'arrival_multiplier': lam,
                            'triage_mode': mode,
                            'planner_policy': policy,
                            'perturbation_profile': pert,
                        }
                    )
    return grid


def full_grid_params() -> list[dict[str, Any]]:
    grid = []
    for lam in (0.8, 1.0, 1.2, 1.5):
        for mode in ('rules_baseline', 'single_agent', 'multi_agent_verifier', 'hybrid_grounded'):
            for policy in ('greedy', 'conservative', 'hybrid_bpso'):
                for pert in ('baseline', 'stress'):
                    grid.append(
                        {
                            'arrival_multiplier': lam,
                            'triage_mode': mode,
                            'planner_policy': policy,
                            'perturbation_profile': pert,
                        }
                    )
    return grid


def sensitivity_rank(cells: list[SweepCell], metric: str = 'sla_violation_rate') -> list[dict[str, Any]]:
    """Rank parameters by mean metric difference across levels (tornado chart source)."""
    if not cells:
        return []

    ranks = []
    for param in ('arrival_multiplier', 'triage_mode', 'planner_policy', 'perturbation_profile'):
        levels = sorted({c.params[param] for c in cells}, key=lambda x: str(x))
        level_means: list[dict[str, Any]] = []
        for level in levels:
            values = [
                float(c.metrics.get(metric, {}).get('mean', 0.0))
                for c in cells
                if c.params.get(param) == level
            ]
            if values:
                level_means.append({'level': level, 'mean': statistics.fmean(values)})
        if len(level_means) >= 2:
            means = [row['mean'] for row in level_means]
            delta = max(means) - min(means)
            ranks.append(
                {
                    'parameter': param,
                    'metric': metric,
                    'delta': round(delta, 6),
                    'levels': len(level_means),
                    'level_means': [
                        {'level': row['level'], 'mean': round(row['mean'], 6)}
                        for row in sorted(level_means, key=lambda r: r['mean'])
                    ],
                    'low': min(level_means, key=lambda r: r['mean']),
                    'high': max(level_means, key=lambda r: r['mean']),
                }
            )
    ranks.sort(key=lambda x: x['delta'], reverse=True)
    return ranks
