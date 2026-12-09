"""CLI MetaPlanner: ``python -m app.metaplanner.cli --config ... --out ...``."""
from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .io import save_result
from .optimize import optimize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="MetaPlanner Core CLI")
    parser.add_argument("--config", required=True, help="Path to YAML config")
    parser.add_argument("--out", required=True, help="Output directory")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    cfg = load_config(args.config)
    result = optimize(cfg)
    save_result(result, args.out)
    print(f"[OK] saved results to {Path(args.out).resolve()}")
    print(f"objective_total={result.best_metrics.objective_total:.3f}")


if __name__ == "__main__":
    main()
