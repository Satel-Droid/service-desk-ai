"""CLI Simulation Lab: ``python -m app.simulation.cli --calibrate | --sweep``."""
from __future__ import annotations

import argparse
import json

from app.simulation.calibrate import calibrate_from_research
from app.simulation.service import run_simulation, run_sweep


def main() -> None:
    parser = argparse.ArgumentParser(description='Service Desk DES imitation model')
    parser.add_argument('--calibrate', action='store_true', help='Build triage calibration from research_runs')
    parser.add_argument('--run', action='store_true', help='Single simulation run')
    parser.add_argument('--sweep', action='store_true', help='Parameter sweep')
    parser.add_argument('--full-grid', action='store_true', help='Use full scientific grid (slow)')
    parser.add_argument('--replications', type=int, default=20)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--lambda', dest='arrival_multiplier', type=float, default=1.0)
    args = parser.parse_args()

    if args.calibrate:
        payload = calibrate_from_research()
        print(json.dumps({'calibration_source': payload.get('source')}, ensure_ascii=False, indent=2))
        return

    config = {
        'replications': args.replications,
        'seed': args.seed,
        'arrival_multiplier': args.arrival_multiplier,
        'defense_grid': not args.full_grid,
    }
    if args.sweep or not args.run:
        result = run_sweep(config)
    else:
        result = run_simulation(config)
    print(json.dumps({
        'run_id': result.get('run_id'),
        'kind': result.get('kind'),
        'grid_size': result.get('grid_size'),
        'sensitivity_rank': result.get('sensitivity_rank'),
        'metrics': result.get('metrics'),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
