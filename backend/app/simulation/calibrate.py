"""Калибровка имитационной модели по результатам исследовательского прогона
(точность триажа, доля эскалаций).
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from app.simulation.io import calibration_path, ensure_dirs
from app.simulation.models import TRIAGE_MODES


DEFAULT_ACCURACY = {
    'rules_baseline': 0.62,
    'single_agent': 0.71,
    'multi_agent_verifier': 0.78,
    'hybrid_grounded': 0.84,
}

DEFAULT_REVIEW_RATE = {
    'rules_baseline': 0.55,
    'single_agent': 0.42,
    'multi_agent_verifier': 0.38,
    'hybrid_grounded': 0.32,
}


def _research_runs_root() -> Path:
    return Path(__file__).resolve().parents[2] / 'research_runs'


def _load_cases_csv(run_dir: Path) -> list[dict[str, str]]:
    path = run_dir / 'cases.csv'
    if not path.exists():
        return []
    with path.open('r', encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def _find_latest_run_dir() -> Path | None:
    root = _research_runs_root()
    if not root.exists():
        return None
    dirs = sorted([p for p in root.iterdir() if p.is_dir()], key=lambda p: p.name, reverse=True)
    return dirs[0] if dirs else None


def build_default_calibration() -> dict[str, Any]:
    """Synthetic calibration when research cases are not yet available."""
    by_mode: dict[str, Any] = {}
    for mode in TRIAGE_MODES:
        acc = DEFAULT_ACCURACY[mode]
        by_mode[mode] = {
            'accuracy': acc,
            'review_rate': DEFAULT_REVIEW_RATE[mode],
            'by_perturbation': {
                'baseline': {'accuracy': min(0.98, acc + 0.08), 'review_rate': DEFAULT_REVIEW_RATE[mode] * 0.7},
                'grammar_errors': {'accuracy': acc - 0.04, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.05},
                'language_mix': {'accuracy': acc - 0.05, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.1},
                'vague_request': {'accuracy': acc - 0.12, 'review_rate': min(0.9, DEFAULT_REVIEW_RATE[mode] * 1.4)},
                'non_addressed': {'accuracy': acc - 0.06, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.15},
                'attachment_image_printed': {'accuracy': acc - 0.07, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.1},
                'attachment_image_handwritten': {'accuracy': acc - 0.11, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.25},
                'attachment_voice': {'accuracy': acc - 0.09, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.2},
                'out_of_kb': {'accuracy': acc - 0.08, 'review_rate': DEFAULT_REVIEW_RATE[mode] * 1.15},
            },
            'error_mass': {
                'Сетевая инфраструктура': 0.25,
                'Рабочее место': 0.2,
                'Учётные записи': 0.2,
                'Прикладные системы': 0.2,
                'Инцидент ИБ': 0.15,
            },
        }
    return {
        'source': 'synthetic_defaults',
        'modes': by_mode,
        'notes': 'Built without research_runs; replace via POST /api/simulation/calibrate after research suite.',
    }


def calibrate_from_research(run_id: str | None = None) -> dict[str, Any]:
    ensure_dirs()
    run_dir = None
    if run_id:
        candidate = _research_runs_root() / run_id
        if candidate.exists():
            run_dir = candidate
    if run_dir is None:
        run_dir = _find_latest_run_dir()

    if run_dir is None:
        payload = build_default_calibration()
        calibration_path().write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        return payload

    rows = _load_cases_csv(run_dir)
    if not rows:
        payload = build_default_calibration()
        payload['source'] = f'empty_cases:{run_dir.name}'
        calibration_path().write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        return payload

    # Aggregate accuracy / review by mode and perturbation
    stats: dict[str, dict[str, dict[str, list[int]]]] = defaultdict(lambda: defaultdict(lambda: {'ok': [], 'review': []}))
    errors: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for row in rows:
        mode = row.get('mode') or row.get('triage_mode') or 'hybrid_grounded'
        pert = row.get('perturbation') or row.get('perturbation_type') or 'baseline'
        expected = row.get('expected_category') or row.get('category_expected') or ''
        predicted = row.get('predicted_category') or row.get('category_predicted') or ''
        correct = 1 if (row.get('category_correct') in {'1', 'true', 'True', True}) or (expected and expected == predicted) else 0
        if 'category_correct' in row and row['category_correct'] not in {'', None}:
            correct = 1 if str(row['category_correct']).lower() in {'1', 'true', 'yes'} else 0
        review = 1 if str(row.get('needs_human_review', row.get('review', '0'))).lower() in {'1', 'true', 'yes'} else 0
        stats[mode][pert]['ok'].append(correct)
        stats[mode][pert]['review'].append(review)
        if not correct and predicted:
            errors[mode][predicted] += 1

    by_mode: dict[str, Any] = {}
    for mode, pert_map in stats.items():
        all_ok = [v for bucket in pert_map.values() for v in bucket['ok']]
        all_rev = [v for bucket in pert_map.values() for v in bucket['review']]
        by_pert = {}
        for pert, bucket in pert_map.items():
            ok = bucket['ok']
            rev = bucket['review']
            by_pert[pert] = {
                'accuracy': (sum(ok) / len(ok)) if ok else DEFAULT_ACCURACY.get(mode, 0.7),
                'review_rate': (sum(rev) / len(rev)) if rev else DEFAULT_REVIEW_RATE.get(mode, 0.4),
            }
        err = errors.get(mode) or {}
        total_err = sum(err.values()) or 1
        by_mode[mode] = {
            'accuracy': (sum(all_ok) / len(all_ok)) if all_ok else DEFAULT_ACCURACY.get(mode, 0.7),
            'review_rate': (sum(all_rev) / len(all_rev)) if all_rev else DEFAULT_REVIEW_RATE.get(mode, 0.4),
            'by_perturbation': by_pert,
            'error_mass': {k: v / total_err for k, v in err.items()} or build_default_calibration()['modes']['hybrid_grounded']['error_mass'],
        }

    # Fill missing modes with defaults
    defaults = build_default_calibration()['modes']
    for mode in TRIAGE_MODES:
        by_mode.setdefault(mode, defaults[mode])

    payload = {
        'source': f'research_run:{run_dir.name}',
        'run_dir': str(run_dir),
        'modes': by_mode,
        'n_cases': len(rows),
    }
    calibration_path().write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    return payload


def load_calibration() -> dict[str, Any]:
    path = calibration_path()
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return calibrate_from_research()
