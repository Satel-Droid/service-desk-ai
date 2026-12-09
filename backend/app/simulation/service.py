"""Сервисный слой Simulation Lab: одиночный прогон и sweep для API."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.simulation.calibrate import load_calibration
from app.simulation.engine import run_replication, run_replication_detailed
from app.simulation.io import save_run, utc_now
from app.simulation.models import SimulationConfig
from app.simulation.sweep import (
    aggregate_replications,
    defense_grid_params,
    full_grid_params,
    run_cell,
    sensitivity_rank,
)


def run_simulation(config_data: dict[str, Any] | None = None) -> dict[str, Any]:
    config = SimulationConfig.from_dict(config_data)
    calibration = load_calibration()
    replications = [
        run_replication(config, calibration, replication_id=i).to_dict()
        for i in range(config.replications)
    ]
    detailed0 = run_replication_detailed(config, calibration, replication_id=0)
    metrics = aggregate_replications(replications)
    payload = {
        'kind': 'single_run',
        'run_id': f"sim_run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
        'generated_at': utc_now(),
        'config': config.to_dict(),
        'calibration_source': calibration.get('source'),
        'metrics': metrics,
        'replications': replications,
        'timeline': detailed0.get('timeline') or [],
        'cells': [
            {
                'params': {
                    'arrival_multiplier': config.arrival_multiplier,
                    'triage_mode': config.triage_mode,
                    'planner_policy': config.planner_policy,
                    'perturbation_profile': config.perturbation_profile,
                },
                'n_replications': config.replications,
                'metrics': metrics,
            }
        ],
        'sensitivity_rank': [],
    }
    save_run(payload)
    return payload


def run_sweep(config_data: dict[str, Any] | None = None) -> dict[str, Any]:
    config = SimulationConfig.from_dict(config_data)
    # Defense default: fewer replications for interactive UI
    if config.defense_grid and config.replications > 20:
        config.replications = 20
    if config.defense_grid and config.replications < 5:
        config.replications = 10

    calibration = load_calibration()
    grid = defense_grid_params() if config.defense_grid else full_grid_params()
    cells = [run_cell(config, params, calibration) for params in grid]
    # Representative DES timeline for UI (baseline hybrid mid load)
    timeline_cfg = SimulationConfig.from_dict(
        {
            **config.to_dict(),
            'arrival_multiplier': 1.2,
            'triage_mode': 'hybrid_grounded',
            'planner_policy': 'hybrid_bpso',
            'perturbation_profile': 'stress',
            'replications': 1,
        }
    )
    timeline_payload = run_replication_detailed(timeline_cfg, calibration, replication_id=0)
    payload = {
        'kind': 'sweep',
        'run_id': f"sim_sweep_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
        'generated_at': utc_now(),
        'config': config.to_dict(),
        'calibration_source': calibration.get('source'),
        'grid_size': len(cells),
        'cells': [cell.to_dict() for cell in cells],
        'sensitivity_rank': sensitivity_rank(cells, metric='sla_violation_rate'),
        'sensitivity_rank_cost': sensitivity_rank(cells, metric='cost_total'),
        'sensitivity_rank_accuracy': sensitivity_rank(cells, metric='triage_accuracy'),
        'timeline': timeline_payload.get('timeline') or [],
    }
    save_run(payload)
    return payload
