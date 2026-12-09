"""Исследовательский прогон AI-триажа на синтетическом корпусе.

Сравниваются режимы: правила (rules baseline), мультиагентный конвейер с верификатором
и гибрид с опорой на базу знаний; для каждого кейса и возмущения (perturbation)
считаются точность категории/приоритета/маршрута и доля эскалаций. Результаты пишутся
в ``research_runs/<timestamp>/``.
"""
from __future__ import annotations

import csv
import json
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from app.agents import intake_agent, routing_agent, triage_agent, verifier_agent
from app.agents.orchestrator import run as run_ai_orchestrator
from app.agents.single_agent import run as run_single_agent
from app.config import research_runs_root
from app.db import init_db
from app.knowledge.service import ticket_knowledge_pack
from app.policy import normalize_policy
from app.repository import get_active_policy
from app.research.generator import load_dataset, load_manifest


RESEARCH_MODES = [
    'rules_baseline',
    'single_agent',
    'multi_agent_verifier',
    'hybrid_grounded',
]


def _run_rules_baseline(ticket: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    intake = intake_agent.run(ticket)
    triage = triage_agent.run(ticket, intake)
    routing = routing_agent.run(ticket, triage)
    verification = verifier_agent.run(ticket, intake, triage, routing, policy_settings=policy)
    return {
        'category': triage['category'],
        'priority': triage['priority'],
        'assigned_group': routing['assigned_group'],
        'confidence': triage['confidence'],
        'needs_human_review': verification['needs_human_review'],
        'grounding_status': 'no_context',
        'citations': [],
        'explanation': triage['explanation'],
        'next_step': routing['routing_reason'],
    }


def _run_multi_agent_verifier(ticket: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    result = _run_rules_baseline(ticket, policy)
    result['explanation'] = (
        f"multi-agent+verifier: {result['explanation']}; review={result['needs_human_review']}"
    )
    return result


def _run_hybrid_grounded(ticket: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    knowledge_context = ticket_knowledge_pack(ticket, allow_external=True)
    return run_ai_orchestrator(ticket, knowledge_context=knowledge_context, policy_settings=policy)


def _dispatch_mode(mode_name: str, ticket: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    if mode_name == 'rules_baseline':
        return _run_rules_baseline(ticket, policy)
    if mode_name == 'single_agent':
        return run_single_agent(ticket)
    if mode_name == 'multi_agent_verifier':
        return _run_multi_agent_verifier(ticket, policy)
    if mode_name == 'hybrid_grounded':
        return _run_hybrid_grounded(ticket, policy)
    raise ValueError(f'Unknown research mode: {mode_name}')


def _evaluate_case(
    case: dict[str, Any],
    *,
    mode_name: str,
    policy: dict[str, Any],
) -> dict[str, Any]:
    ticket = {
        'title': case['title'],
        'description': case['description'],
        'reporter': case['reporter'],
        'department': case['department'],
        'impacted_users': case['impacted_users'],
        'status': 'new',
        'created_at': f"{case.get('period_date', '2026-04-04')}T00:00:00+00:00",
    }
    start = time.perf_counter()
    result = _dispatch_mode(mode_name, ticket, policy)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    citations = result.get('citations') or []
    grounding_status = result.get('grounding_status', 'no_context')
    grounded = bool(citations) and grounding_status in {
        'grounded', 'lexical_only', 'external_supplement', 'external_live',
    }
    external_used = any(
        item.get('trust_level') in {'external', 'external_live'}
        or str(item.get('source', '')).startswith('external')
        for item in citations
    )
    live_fetch_used = any(item.get('trust_level') == 'external_live' for item in citations)
    return {
        'case_id': case['id'],
        'mode': mode_name,
        'title': case['title'],
        'perturbation_type': case.get('perturbation_type', 'baseline'),
        'language_mix': case.get('language_mix', False),
        'vague_request': case.get('vague_request', False),
        'attachment_kind': case.get('attachment_kind'),
        'expects_external_knowledge': case.get('expects_external_knowledge', False),
        'expected_category': case['expected_category'],
        'predicted_category': result['category'],
        'expected_priority': case['expected_priority'],
        'predicted_priority': result['priority'],
        'expected_assigned_group': case['expected_assigned_group'],
        'predicted_assigned_group': result['assigned_group'],
        'category_correct': result['category'] == case['expected_category'],
        'priority_correct': result['priority'] == case['expected_priority'],
        'routing_correct': result['assigned_group'] == case['expected_assigned_group'],
        'needs_human_review': bool(result['needs_human_review']),
        'grounded': grounded,
        'external_knowledge_used': external_used,
        'live_fetch_used': live_fetch_used,
        'grounding_status': grounding_status,
        'time_to_triage_ms': elapsed_ms,
    }


def _summarize(mode_name: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = max(len(rows), 1)
    return {
        'mode': mode_name,
        'total_cases': len(rows),
        'category_accuracy': round(sum(1 for row in rows if row['category_correct']) / total, 4),
        'priority_accuracy': round(sum(1 for row in rows if row['priority_correct']) / total, 4),
        'routing_accuracy': round(sum(1 for row in rows if row['routing_correct']) / total, 4),
        'review_rate': round(sum(1 for row in rows if row['needs_human_review']) / total, 4),
        'grounded_coverage': round(sum(1 for row in rows if row['grounded']) / total, 4),
        'external_knowledge_rate': round(sum(1 for row in rows if row['external_knowledge_used']) / total, 4),
        'time_to_triage_ms': round(mean(row['time_to_triage_ms'] for row in rows), 2) if rows else 0.0,
    }


def _summarize_by_perturbation(rows: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[row['perturbation_type']].append(row)
    return {key: _summarize(key, bucket) for key, bucket in sorted(buckets.items())}


def _write_report(target_dir: Path, summary: dict[str, Any], metrics: dict[str, Any]) -> None:
    lines = [
        '# Research Run Report',
        '',
        f"- Run id: `{summary['run_id']}`",
        f"- Generated at: `{summary['generated_at']}`",
        f"- Dataset size: `{summary['dataset_size']}`",
        f"- Period: `{summary.get('period_start')}` — `{summary.get('period_end')}`",
        '',
        '| Mode | Category | Priority | Routing | Review | Grounded | External KB | Mean ms |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for mode in summary['modes']:
        metric = metrics[mode]
        lines.append(
            f"| {mode} | {metric['category_accuracy']:.2%} | {metric['priority_accuracy']:.2%} | "
            f"{metric['routing_accuracy']:.2%} | {metric['review_rate']:.2%} | "
            f"{metric['grounded_coverage']:.2%} | {metric['external_knowledge_rate']:.2%} | "
            f"{metric['time_to_triage_ms']:.2f} |"
        )
    lines.extend(['', '## Perturbation breakdown (hybrid_grounded)', ''])
    perturbation = metrics.get('perturbation_breakdown', {}).get('hybrid_grounded', {})
    if perturbation:
        lines.append('| Perturbation | Category | Priority | Routing |')
        lines.append('| --- | ---: | ---: | ---: |')
        for key, metric in perturbation.items():
            lines.append(
                f"| {key} | {metric['category_accuracy']:.2%} | {metric['priority_accuracy']:.2%} | {metric['routing_accuracy']:.2%} |"
            )
    (target_dir / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def run_research_suite() -> dict[str, Any]:
    init_db()
    dataset = load_dataset()
    manifest = load_manifest()
    policy = normalize_policy(get_active_policy())
    generated_at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    run_id = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    target_dir = research_runs_root() / run_id
    target_dir.mkdir(parents=True, exist_ok=True)

    case_rows: list[dict[str, Any]] = []
    metrics: dict[str, Any] = {}
    perturbation_breakdown: dict[str, dict[str, Any]] = {}

    for mode_name in RESEARCH_MODES:
        mode_rows = [_evaluate_case(case, mode_name=mode_name, policy=policy) for case in dataset]
        case_rows.extend(mode_rows)
        metrics[mode_name] = _summarize(mode_name, mode_rows)
        perturbation_breakdown[mode_name] = _summarize_by_perturbation(mode_rows)

    metrics['perturbation_breakdown'] = perturbation_breakdown

    summary = {
        'run_id': run_id,
        'generated_at': generated_at,
        'dataset_size': len(dataset),
        'modes': RESEARCH_MODES,
        'period_start': manifest.get('period_start'),
        'period_end': manifest.get('period_end'),
        'dataset_manifest': manifest,
        'policy': policy,
    }

    (target_dir / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    (target_dir / 'metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    with (target_dir / 'cases.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(case_rows[0].keys()))
        writer.writeheader()
        writer.writerows(case_rows)
    _write_report(target_dir, summary, metrics)
    return load_latest_research_run() or {
        'available': True,
        'summary': summary,
        'metrics': metrics,
        'cases': case_rows[:24],
        'report_markdown': (target_dir / 'report.md').read_text(encoding='utf-8'),
    }


def load_latest_research_run() -> dict[str, Any] | None:
    root = research_runs_root()
    if not root.exists():
        return None

    candidates = sorted([path for path in root.iterdir() if path.is_dir()], reverse=True)
    for candidate in candidates:
        summary_path = candidate / 'summary.json'
        metrics_path = candidate / 'metrics.json'
        cases_path = candidate / 'cases.csv'
        report_path = candidate / 'report.md'
        if not all(path.exists() for path in [summary_path, metrics_path, cases_path, report_path]):
            continue

        summary = json.loads(summary_path.read_text(encoding='utf-8'))
        metrics = json.loads(metrics_path.read_text(encoding='utf-8'))
        with cases_path.open('r', encoding='utf-8', newline='') as handle:
            cases = list(csv.DictReader(handle))
        return {
            'available': True,
            'summary': summary,
            'metrics': metrics,
            'cases': cases[:48],
            'report_markdown': report_path.read_text(encoding='utf-8'),
        }
    return None