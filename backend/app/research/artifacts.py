"""Build a strong research artifact bundle for thesis and commission demo."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path
from typing import Any

from app.research.export import export_dataset_bundle, export_research_run_bundle
from app.research.generator import load_manifest
from app.research.service import load_latest_research_run


ARTIFACTS_ROOT = Path(__file__).resolve().parents[3] / 'artifacts' / 'research_bundle'


def build_research_artifact_bundle() -> dict[str, Any]:
    ARTIFACTS_ROOT.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    dataset_bundle = export_dataset_bundle()
    latest = load_latest_research_run()

    (ARTIFACTS_ROOT / 'dataset_manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    (ARTIFACTS_ROOT / 'dataset_full.json').write_text(
        json.dumps(dataset_bundle['dataset'], ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    sample_cases = dataset_bundle['dataset'][:24]
    (ARTIFACTS_ROOT / 'dataset_sample_24.json').write_text(
        json.dumps(sample_cases, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    if latest:
        research_bundle = export_research_run_bundle()
        (ARTIFACTS_ROOT / 'research_summary.json').write_text(
            json.dumps(research_bundle['summary'], ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        (ARTIFACTS_ROOT / 'research_metrics.json').write_text(
            json.dumps(research_bundle['metrics'], ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        if research_bundle.get('cases'):
            cases_path = ARTIFACTS_ROOT / 'research_cases_sample.csv'
            with cases_path.open('w', encoding='utf-8', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=list(research_bundle['cases'][0].keys()))
                writer.writeheader()
                writer.writerows(research_bundle['cases'][:48])
        (ARTIFACTS_ROOT / 'research_report.md').write_text(
            research_bundle.get('report_markdown', ''),
            encoding='utf-8',
        )

    readme = f"""# Research Artifact Bundle

Сформировано для магистерской работы и демонстрации комиссии.

## Состав
- `dataset_manifest.json` — методика и статистика корпуса ({manifest['total_cases']} кейсов)
- `dataset_full.json` — полный синтетический корпус
- `dataset_sample_24.json` — срез для быстрого просмотра
- `research_summary.json` / `research_metrics.json` — последний эксперимент (если есть)
- `research_cases_sample.csv` — срез cases.csv
- `research_report.md` — markdown-отчёт

## Период корпуса
{manifest.get('period_start')} — {manifest.get('period_end')}

## Воспроизведение
```bash
cd backend
python -c "from app.research.generator import write_dataset; write_dataset(variants_per_perturbation=2)"
python -m app.research.runner
python -c "from app.research.artifacts import build_research_artifact_bundle; print(build_research_artifact_bundle())"
```
"""
    (ARTIFACTS_ROOT / 'README.md').write_text(readme, encoding='utf-8')

    return {
        'bundle_path': str(ARTIFACTS_ROOT),
        'dataset_size': manifest['total_cases'],
        'has_research_run': bool(latest),
        'files': sorted(path.name for path in ARTIFACTS_ROOT.iterdir() if path.is_file()),
    }