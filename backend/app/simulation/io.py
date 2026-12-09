"""Файловое хранение прогонов имитации и экспорт bundle (JSON/CSV/Markdown)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def simulation_root() -> Path:
    return Path(__file__).resolve().parents[2] / 'simulation_runs'


def artifacts_root() -> Path:
    return Path(__file__).resolve().parents[3] / 'artifacts' / 'simulation_bundle'


def ensure_dirs() -> None:
    simulation_root().mkdir(parents=True, exist_ok=True)
    artifacts_root().mkdir(parents=True, exist_ok=True)


def calibration_path() -> Path:
    ensure_dirs()
    return simulation_root() / 'calibration.json'


def latest_pointer_path() -> Path:
    ensure_dirs()
    return simulation_root() / 'latest.json'


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def save_run(payload: dict[str, Any]) -> Path:
    ensure_dirs()
    run_id = payload.get('run_id') or f"sim_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
    run_dir = simulation_root() / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    payload = {**payload, 'run_id': run_id, 'saved_at': utc_now()}
    (run_dir / 'result.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    # Flatten cells for CSV-ish markdown
    cells = payload.get('cells') or []
    if cells:
        lines = ['arrival_multiplier,triage_mode,planner_policy,perturbation_profile,sla_mean,sla_ci_low,sla_ci_high,accuracy_mean,cost_mean']
        for cell in cells:
            p = cell.get('params') or {}
            m = cell.get('metrics') or {}
            sla = m.get('sla_violation_rate') or {}
            acc = m.get('triage_accuracy') or {}
            cost = m.get('cost_total') or {}
            lines.append(
                f"{p.get('arrival_multiplier')},{p.get('triage_mode')},{p.get('planner_policy')},"
                f"{p.get('perturbation_profile')},{sla.get('mean')},{sla.get('ci95_low')},{sla.get('ci95_high')},"
                f"{acc.get('mean')},{cost.get('mean')}"
            )
        (run_dir / 'sensitivity_matrix.csv').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    latest_pointer_path().write_text(json.dumps({'run_id': run_id, 'path': str(run_dir)}, ensure_ascii=False, indent=2), encoding='utf-8')
    return run_dir


def load_latest_run() -> dict[str, Any] | None:
    pointer = latest_pointer_path()
    if not pointer.exists():
        return None
    meta = json.loads(pointer.read_text(encoding='utf-8'))
    run_id = meta.get('run_id')
    if not run_id:
        return None
    path = simulation_root() / run_id / 'result.json'
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding='utf-8'))


def export_latest_bundle() -> dict[str, Any]:
    ensure_dirs()
    latest = load_latest_run()
    if not latest:
        raise FileNotFoundError('Simulation artifacts not found. Run POST /api/simulation/sweep first.')

    root = artifacts_root()
    (root / 'simulation_summary.json').write_text(
        json.dumps(
            {
                'run_id': latest.get('run_id'),
                'generated_at': latest.get('saved_at') or latest.get('generated_at'),
                'config': latest.get('config'),
                'kind': latest.get('kind'),
                'sensitivity_rank': latest.get('sensitivity_rank'),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding='utf-8',
    )
    (root / 'simulation_result.json').write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding='utf-8')
    sens = simulation_root() / latest['run_id'] / 'sensitivity_matrix.csv'
    if sens.exists():
        (root / 'sensitivity_matrix.csv').write_text(sens.read_text(encoding='utf-8'), encoding='utf-8')

    report = _markdown_report(latest)
    (root / 'simulation_report.md').write_text(report, encoding='utf-8')
    readme = (
        '# Simulation Bundle\n\n'
        f"- run_id: `{latest.get('run_id')}`\n"
        f"- kind: `{latest.get('kind')}`\n"
        '- Files: simulation_summary.json, simulation_result.json, sensitivity_matrix.csv, simulation_report.md\n'
    )
    (root / 'README.md').write_text(readme, encoding='utf-8')
    return {
        'run_id': latest.get('run_id'),
        'path': str(root),
        'files': sorted(p.name for p in root.iterdir() if p.is_file()),
    }


def _markdown_report(latest: dict[str, Any]) -> str:
    lines = [
        '# Имитационная модель потока заявок',
        '',
        f"- run_id: `{latest.get('run_id')}`",
        f"- kind: `{latest.get('kind')}`",
        f"- generated: `{latest.get('saved_at') or latest.get('generated_at')}`",
        '',
        '## Sensitivity rank (влияние на SLA)',
        '',
    ]
    for item in latest.get('sensitivity_rank') or []:
        lines.append(f"- **{item.get('parameter')}**: ΔSLA ≈ {item.get('delta'):.4f}")
    lines.extend(['', '## Ячейки сетки (mean ± CI95 SLA)', ''])
    for cell in latest.get('cells') or []:
        p = cell.get('params') or {}
        sla = (cell.get('metrics') or {}).get('sla_violation_rate') or {}
        lines.append(
            f"- λ={p.get('arrival_multiplier')}, mode={p.get('triage_mode')}, policy={p.get('planner_policy')}, "
            f"pert={p.get('perturbation_profile')}: "
            f"{sla.get('mean', 0):.3f} [{sla.get('ci95_low', 0):.3f}; {sla.get('ci95_high', 0):.3f}]"
        )
    lines.append('')
    return '\n'.join(lines)
