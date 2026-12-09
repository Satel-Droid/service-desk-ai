"""Сохранение результата оптимизации MetaPlanner в файлы (JSON/CSV/Markdown)."""
from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from .models import PlannerResult


def save_result(result: PlannerResult, out_dir: str | Path) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "best_plan.json").write_text(json.dumps(result.best_vector, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(asdict(result.best_metrics), ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "metadata.json").write_text(json.dumps(result.metadata or {}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "readable_plan.md").write_text(result.readable_plan, encoding="utf-8")
    with (out / "scenario_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(result.scenario_metrics[0]).keys()))
        writer.writeheader()
        for row in result.scenario_metrics:
            writer.writerow(asdict(row))
