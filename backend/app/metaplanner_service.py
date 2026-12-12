"""Сервисный слой MetaPlanner: запуск BPSO-оптимизации и подготовка ответа для UI.

``run_metaplanner`` загружает сценарный конфиг (``metaplanner/default_config.yaml``),
вызывает ``app.metaplanner.optimize.optimize`` и строит payload: сводка метрик,
сравнение с базовыми стратегиями (greedy/conservative), политика по слотам,
рекомендации и объяснения. Последний результат кешируется в ``backend/metaplanner/``.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from app import repository
from app.config import resolve_sqlite_path, settings
from app.db import utc_now_iso
from app.metaplanner.baselines import build_conservative_vector, build_greedy_vector
from app.metaplanner.config import load_config_data
from app.metaplanner.encoding import PlanCodec
from app.metaplanner.evaluate import evaluate_vector
from app.metaplanner.io import save_result
from app.metaplanner.optimize import optimize


METAPLANNER_DIR = Path(__file__).resolve().parent / 'metaplanner'
DEFAULT_CONFIG_PATH = METAPLANNER_DIR / 'default_config.yaml'
LATEST_FILENAME = 'latest_payload.json'


def _artifacts_dir() -> Path:
    return resolve_sqlite_path(settings.database_url).parent / 'metaplanner'


def default_config_text() -> str:
    return DEFAULT_CONFIG_PATH.read_text(encoding='utf-8')


def default_config_dict() -> dict[str, Any]:
    return yaml.safe_load(default_config_text())


def _config_overview(cfg) -> dict[str, Any]:
    return {
        'slots': cfg.num_slots,
        'resources': cfg.num_resources,
        'classes': cfg.num_classes,
        'scenarios': len(cfg.scenarios),
        'risk_alpha': cfg.risk_alpha,
        'lambda_cvar': cfg.lambda_cvar,
        'reserve_capacity_bonus': cfg.reserve_capacity_bonus,
        'overflow_capacity': cfg.overflow_capacity,
        'particles': cfg.bpso.particles,
        'iterations': cfg.bpso.iterations,
        'seed': cfg.bpso.seed,
    }


def default_config_payload() -> dict[str, Any]:
    config_dict = default_config_dict()
    cfg = load_config_data(config_dict)
    return {
        'source': 'default',
        'config_path': str(DEFAULT_CONFIG_PATH),
        'config_yaml': default_config_text(),
        'config': config_dict,
        'config_overview': _config_overview(cfg),
    }


def _method_label(method_id: str) -> str:
    return {
        'greedy': 'Greedy baseline',
        'conservative': 'Conservative baseline',
        'hybrid': 'Hybrid BPSO',
    }.get(method_id, method_id)


def _preferred_for(method_id: str) -> str:
    return {
        'greedy': 'минимизация стоимости и быстрый старт',
        'conservative': 'жёсткий SLA-фокус с запасом по людям',
        'hybrid': 'баланс SLA, стоимости и риска по сценариям',
    }.get(method_id, 'экспериментальный сценарий')


def _scenario_probabilities(cfg) -> dict[str, float]:
    total = sum(float(item.probability) for item in cfg.scenarios) or 1.0
    return {item.id: float(item.probability) / total for item in cfg.scenarios}


def _scenario_demand(cfg, scenario_id: str) -> int:
    for scenario in cfg.scenarios:
        if scenario.id != scenario_id:
            continue
        total = 0
        for ticket_class in cfg.ticket_classes:
            total += sum(int(value) for value in scenario.arrivals_by_class.get(ticket_class.id, []))
        return total
    return 0


def _risk_level_by_rate(rate_pct: float) -> str:
    if rate_pct >= 6.0:
        return 'critical'
    if rate_pct >= 3.0:
        return 'high'
    if rate_pct >= 1.5:
        return 'medium'
    return 'low'


def _human_mode(ticket_class, active_slots: list[str]) -> tuple[str, str]:
    if not active_slots:
        return 'manual', 'manual only'
    if ticket_class.ai_quality >= 0.85:
        return 'enabled', 'AI enabled'
    if ticket_class.ai_quality >= 0.70:
        return 'guarded', 'guarded AI'
    if ticket_class.ai_quality >= 0.55:
        return 'limited', 'limited AI'
    return 'manual', 'manual only'


def _round_trip(value: float) -> float:
    return round(float(value), 2)


def _enrich_scenario_metrics(cfg, scenario_metrics: list[Any]) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for item in scenario_metrics:
        row = asdict(item) if hasattr(item, 'scenario_id') else dict(item)
        demand_total = _scenario_demand(cfg, row['scenario_id'])
        sla_rate_pct = 100.0 * float(row['sla_viol']) / max(demand_total, 1)
        service_coverage_pct = 100.0 * float(row['served']) / max(demand_total, 1)
        row.update(
            {
                'demand_total': demand_total,
                'sla_viol_rate_pct': _round_trip(sla_rate_pct),
                'service_coverage_pct': _round_trip(service_coverage_pct),
                'risk_level': _risk_level_by_rate(sla_rate_pct),
            }
        )
        enriched.append(row)
    return enriched


def _enrich_summary(cfg, summary: Any, scenario_metrics: list[dict[str, Any]]) -> dict[str, Any]:
    row = asdict(summary) if hasattr(summary, 'objective_total') else dict(summary)
    probabilities = _scenario_probabilities(cfg)
    weighted_demand = sum(
        probabilities.get(item['scenario_id'], 0.0) * float(item['demand_total'])
        for item in scenario_metrics
    )
    sla_rate_pct = 100.0 * float(row['sla_viol']) / max(weighted_demand, 1.0)
    service_coverage_pct = 100.0 * float(row['served']) / max(weighted_demand, 1.0)
    row.update(
        {
            'sla_viol_rate_pct': _round_trip(sla_rate_pct),
            'service_coverage_pct': _round_trip(service_coverage_pct),
            'risk_level': _risk_level_by_rate(sla_rate_pct),
            'queue_pressure_index': _round_trip(float(row['avg_wait']) + float(row['backlog']) * 0.8 + sla_rate_pct * 1.2),
        }
    )
    return row


def _sorted_counter(counter: Counter[str]) -> list[dict[str, Any]]:
    return [
        {'name': name, 'value': value}
        for name, value in sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    ]


def _operations_snapshot(viewer: dict[str, Any] | None = None) -> dict[str, Any]:
    # Оперативный срез строится в пределах контура пользователя (admin / Total operator — все контуры)
    items = repository.list_tickets(viewer=viewer)
    stats = repository.get_dashboard_stats(viewer=viewer)
    risk_distribution = Counter((item.get('sla_risk_level') or 'unknown') for item in items)
    group_distribution = Counter((item.get('assigned_group') or 'unassigned') for item in items)
    status_distribution = Counter((item.get('status') or 'unknown') for item in items)

    top_risks = []
    for item in items:
        if item.get('sla_risk_level') not in {'critical', 'high'}:
            continue
        top_risks.append(
            {
                'id': item['id'],
                'title': item['title'],
                'risk_level': item.get('sla_risk_level') or 'unknown',
                'status': item.get('status') or 'unknown',
                'assigned_group': item.get('assigned_group') or 'unassigned',
                'next_step': item.get('next_step') or 'Требуется ручная проверка.',
                'updated_at': item.get('updated_at'),
            }
        )
        if len(top_risks) >= 5:
            break

    return {
        'stats': stats,
        'risk_distribution': _sorted_counter(risk_distribution),
        'group_distribution': _sorted_counter(group_distribution),
        'status_distribution': _sorted_counter(status_distribution),
        'top_risks': top_risks,
    }


def _policy_payload(cfg, vector: list[int]) -> dict[str, Any]:
    codec = PlanCodec(cfg)
    tensors = codec.decode(np.asarray(vector, dtype=np.int8))

    resource_rows = []
    slot_summaries = []
    reserve_slots = 0
    overflow_slots = 0
    ai_slots = 0

    for t, slot_label in enumerate(cfg.slot_labels):
        ai_classes = [ticket_class.id for c_idx, ticket_class in enumerate(cfg.ticket_classes) if tensors['a'][c_idx, t] == 1]
        overflow_classes = [ticket_class.id for c_idx, ticket_class in enumerate(cfg.ticket_classes) if tensors['e'][c_idx, t] == 1]
        active_resources = []
        human_groups = []

        for r_idx, resource in enumerate(cfg.resources):
            if tensors['x'][r_idx, t] != 1:
                continue
            assigned = np.where(tensors['y'][r_idx, :, t] == 1)[0]
            class_ids = [cfg.ticket_classes[int(idx)].id for idx in assigned]
            class_names = [cfg.ticket_classes[int(idx)].name for idx in assigned]
            if class_ids:
                human_groups.extend(class_ids)
            active_resources.append(
                {
                    'resource_id': resource.id,
                    'resource_name': resource.name,
                    'reserve_only': resource.reserve_only,
                    'assigned_class_ids': class_ids,
                    'assigned_class_names': class_names,
                }
            )

        if tensors['b'][t] == 1:
            reserve_slots += 1
        if overflow_classes:
            overflow_slots += 1
        if ai_classes:
            ai_slots += 1

        unique_groups = list(dict.fromkeys(human_groups))
        reserve_label = 'reserve on' if tensors['b'][t] == 1 else 'off'
        if overflow_classes and tensors['b'][t] == 1:
            reserve_label = 'reserve + overflow'
        elif overflow_classes:
            reserve_label = 'overflow on'

        slot_summaries.append(
            {
                'slot_index': t,
                'slot_label': slot_label,
                'reserve_enabled': bool(tensors['b'][t] == 1),
                'ai_classes': ai_classes,
                'overflow_classes': overflow_classes,
                'human_groups': unique_groups,
                'active_resources': active_resources,
                'cells': {
                    'ai': ', '.join(ai_classes) if ai_classes else 'manual',
                    'human': ', '.join(unique_groups) if unique_groups else 'off',
                    'reserve': reserve_label,
                },
            }
        )

    for r_idx, resource in enumerate(cfg.resources):
        slots = []
        active_count = 0
        for t, slot_label in enumerate(cfg.slot_labels):
            is_active = bool(tensors['x'][r_idx, t] == 1)
            assigned = np.where(tensors['y'][r_idx, :, t] == 1)[0]
            class_ids = [cfg.ticket_classes[int(idx)].id for idx in assigned]
            class_names = [cfg.ticket_classes[int(idx)].name for idx in assigned]
            if is_active:
                active_count += 1
            slots.append(
                {
                    'slot_index': t,
                    'slot_label': slot_label,
                    'active': is_active,
                    'assigned_class_ids': class_ids,
                    'assigned_class_names': class_names,
                }
            )
        resource_rows.append(
            {
                'resource_id': resource.id,
                'resource_name': resource.name,
                'reserve_only': resource.reserve_only,
                'slot_capacity': resource.slot_capacity,
                'slot_cost': resource.slot_cost,
                'active_slots': active_count,
                'slots': slots,
            }
        )

    ai_policy = []
    for c_idx, ticket_class in enumerate(cfg.ticket_classes):
        active_slots = [cfg.slot_labels[t] for t in range(cfg.num_slots) if tensors['a'][c_idx, t] == 1]
        overflow_enabled = [cfg.slot_labels[t] for t in range(cfg.num_slots) if tensors['e'][c_idx, t] == 1]
        mode, mode_label = _human_mode(ticket_class, active_slots)
        ai_policy.append(
            {
                'class_id': ticket_class.id,
                'class_name': ticket_class.name,
                'mode': mode,
                'mode_label': mode_label,
                'ai_quality': ticket_class.ai_quality,
                'review_share_pct': int(round(ticket_class.min_human_review_share * 100)),
                'ai_capacity': ticket_class.ai_capacity,
                'active_slots': active_slots,
                'overflow_slots': overflow_enabled,
                'compatible_skills': ticket_class.compatible_skills,
            }
        )

    return {
        'slot_headers': cfg.slot_labels,
        'slot_rows': [
            {
                'id': 'ai',
                'label': 'AI policy',
                'tone': 'ai',
                'cells': [{'slot_label': item['slot_label'], 'label': item['cells']['ai'], 'active': item['cells']['ai'] != 'manual'} for item in slot_summaries],
            },
            {
                'id': 'human',
                'label': 'Human allocation',
                'tone': 'human',
                'cells': [{'slot_label': item['slot_label'], 'label': item['cells']['human'], 'active': item['cells']['human'] != 'off'} for item in slot_summaries],
            },
            {
                'id': 'reserve',
                'label': 'Reserve / overflow',
                'tone': 'risk',
                'cells': [{'slot_label': item['slot_label'], 'label': item['cells']['reserve'], 'active': item['cells']['reserve'] != 'off'} for item in slot_summaries],
            },
        ],
        'slots': slot_summaries,
        'resource_rows': resource_rows,
        'ai_policy': ai_policy,
        'summary': {
            'reserve_slots': reserve_slots,
            'overflow_slots': overflow_slots,
            'ai_slots': ai_slots,
        },
    }


def _method_payload(cfg, method_id: str, summary: Any, scenario_metrics: list[Any]) -> dict[str, Any]:
    enriched_scenarios = _enrich_scenario_metrics(cfg, scenario_metrics)
    enriched_summary = _enrich_summary(cfg, summary, enriched_scenarios)
    return {
        'id': method_id,
        'label': _method_label(method_id),
        'preferred_for': _preferred_for(method_id),
        'summary': enriched_summary,
        'scenario_metrics': enriched_scenarios,
    }


def _evaluate_baseline(cfg, method_id: str, vector: np.ndarray) -> dict[str, Any]:
    codec = PlanCodec(cfg)
    rng = np.random.default_rng(cfg.bpso.seed)
    summary, scenario_metrics, _ = evaluate_vector(cfg, vector, codec, rng)
    return _method_payload(cfg, method_id, summary, scenario_metrics)


def _comparison_payload(cfg, hybrid_summary: Any, hybrid_scenarios: list[Any]) -> dict[str, Any]:
    codec = PlanCodec(cfg)
    methods = [
        _evaluate_baseline(cfg, 'greedy', build_greedy_vector(cfg, codec)),
        _evaluate_baseline(cfg, 'conservative', build_conservative_vector(cfg, codec)),
        _method_payload(cfg, 'hybrid', hybrid_summary, hybrid_scenarios),
    ]

    hybrid_method = next(item for item in methods if item['id'] == 'hybrid')
    for method in methods:
        method['delta_vs_hybrid'] = {
            'objective_total': _round_trip(float(method['summary']['objective_total']) - float(hybrid_method['summary']['objective_total'])),
            'cost': _round_trip(float(method['summary']['cost']) - float(hybrid_method['summary']['cost'])),
            'sla_viol_rate_pct': _round_trip(float(method['summary']['sla_viol_rate_pct']) - float(hybrid_method['summary']['sla_viol_rate_pct'])),
        }

    scenario_rows = []
    for scenario in cfg.scenarios:
        entries = []
        for method in methods:
            scenario_row = next(item for item in method['scenario_metrics'] if item['scenario_id'] == scenario.id)
            entries.append(
                {
                    'method_id': method['id'],
                    'method_label': method['label'],
                    **scenario_row,
                }
            )
        winner = min(entries, key=lambda item: float(item['objective']))
        scenario_rows.append(
            {
                'scenario_id': scenario.id,
                'probability': scenario.probability,
                'winner_method_id': winner['method_id'],
                'winner_method_label': winner['method_label'],
                'methods': entries,
            }
        )

    greedy = next(item for item in methods if item['id'] == 'greedy')
    conservative = next(item for item in methods if item['id'] == 'conservative')
    hybrid = hybrid_method
    insights = [
        f"Hybrid BPSO меняет совокупную цель на {hybrid['summary']['objective_total'] - greedy['summary']['objective_total']:+.2f} относительно Greedy baseline.",
        f"Сравнение с conservative: cost {hybrid['summary']['cost'] - conservative['summary']['cost']:+.2f}, SLA {hybrid['summary']['sla_viol_rate_pct'] - conservative['summary']['sla_viol_rate_pct']:+.2f} п.п.",
    ]
    if hybrid['summary']['objective_cvar'] > greedy['summary']['objective_cvar']:
        insights.append('Хвостовой риск всё ещё выше greedy в отдельных сценариях: имеет смысл проверить reserve-слоты и веса SLA.')
    else:
        insights.append('Hybrid BPSO контролирует хвостовой риск не хуже greedy, что хорошо смотрится в научной части как robust-поведение.')

    return {
        'methods': methods,
        'scenarios': scenario_rows,
        'insights': insights,
    }


def _actions_payload(summary: dict[str, Any], policy: dict[str, Any], comparison: dict[str, Any], operations: dict[str, Any]) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    stats = operations['stats']

    if stats['high_risk'] > 0:
        actions.append(
            {
                'severity': 'high',
                'title': 'Синхронизировать резерв с текущей high-risk очередью',
                'detail': f"В операционном контуре уже {stats['high_risk']} заявок high/critical. Имеет смысл проверить reserve-слоты до утверждения смены.",
            }
        )

    if summary['objective_cvar'] - summary['objective_mean'] > 8.0:
        actions.append(
            {
                'severity': 'medium',
                'title': 'Проверить сценарии с плохим хвостом риска',
                'detail': 'Разрыв между mean и CVaR заметный. Для защиты лучше показать, что руководитель видит этот компромисс и может усилить план вручную.',
            }
        )

    manual_classes = [item['class_id'] for item in policy['ai_policy'] if item['mode'] == 'manual']
    if manual_classes:
        actions.append(
            {
                'severity': 'low',
                'title': 'Оставить сложные классы в human-led режиме',
                'detail': f"Классы {', '.join(manual_classes)} не стоит пускать в автообработку без доп. валидации: это усиливает explainability и снижает риск регресса.",
            }
        )

    if not actions:
        actions.append(
            {
                'severity': 'low',
                'title': 'План готов к утверждению',
                'detail': 'Существенных красных флагов не найдено. Можно фиксировать сценарий как базовую политику смены и показывать его на демо.',
            }
        )

    return actions[:3]


def _explanations_payload(cfg, summary: dict[str, Any], policy: dict[str, Any], comparison: dict[str, Any], operations: dict[str, Any]) -> list[str]:
    reserve_slots = [item['slot_label'] for item in policy['slots'] if item['reserve_enabled']]
    high_risk = operations['stats']['high_risk']
    explanations = [
        f"Резерв активируется в слотах: {', '.join(reserve_slots) if reserve_slots else 'не используется'}.",
        f"Суммарный SLA risk score: {summary['sla_viol_rate_pct']:.2f}% при coverage {summary['service_coverage_pct']:.2f}%.",
    ]
    if high_risk:
        explanations.append(f"Manager-layer видит {high_risk} высокорисковых тикетов из текущей очереди и может скорректировать смену до нарушения SLA.")
    explanations.extend(comparison['insights'][:1])
    return explanations


# Сборка ответа UI из результата optimize(): метрики, сравнение, политика, действия, объяснения.
def _build_payload(
    config_dict: dict[str, Any],
    result,
    *,
    source: str,
    viewer: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = load_config_data(config_dict)
    policy = _policy_payload(cfg, result.best_vector)
    comparison = _comparison_payload(cfg, result.best_metrics, result.scenario_metrics)
    hybrid_method = next(item for item in comparison['methods'] if item['id'] == 'hybrid')
    operations = _operations_snapshot(viewer)
    actions = _actions_payload(hybrid_method['summary'], policy, comparison, operations)
    explanations = _explanations_payload(cfg, hybrid_method['summary'], policy, comparison, operations)

    return {
        'generated_at': utc_now_iso(),
        'source': source,
        'config': config_dict,
        'config_overview': _config_overview(cfg),
        'summary': hybrid_method['summary'],
        'scenario_metrics': hybrid_method['scenario_metrics'],
        'metadata': result.metadata or {},
        'readable_plan': result.readable_plan,
        'best_vector': result.best_vector,
        'policy': policy,
        'comparison': comparison,
        'operations': operations,
        'actions': actions,
        'explanations': explanations,
    }


def _latest_payload_path() -> Path:
    return _artifacts_dir() / LATEST_FILENAME


def save_latest_payload(payload: dict[str, Any]) -> None:
    out_dir = _artifacts_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    (_latest_payload_path()).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )


def load_latest_payload() -> dict[str, Any] | None:
    path = _latest_payload_path()
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding='utf-8'))


# Публичная точка запуска оптимизации (используется API /api/metaplanner/run).
def run_metaplanner(
    *,
    raw_config: dict[str, Any] | None = None,
    persist: bool = True,
    viewer: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config_dict = raw_config if raw_config is not None else default_config_dict()
    cfg = load_config_data(config_dict)
    result = optimize(cfg)
    payload = _build_payload(config_dict, result, source='run', viewer=viewer)

    if persist:
        out_dir = _artifacts_dir()
        save_result(result, out_dir)
        save_latest_payload(payload)
        (out_dir / 'config_used.yaml').write_text(
            yaml.safe_dump(config_dict, allow_unicode=True, sort_keys=False),
            encoding='utf-8',
        )

    return payload


def get_latest_or_run(viewer: dict[str, Any] | None = None) -> dict[str, Any]:
    latest = load_latest_payload()
    if latest and latest.get('policy') and latest.get('comparison'):
        latest['operations'] = _operations_snapshot(viewer)
        latest['actions'] = _actions_payload(latest['summary'], latest['policy'], latest['comparison'], latest['operations'])
        latest['explanations'] = _explanations_payload(
            load_config_data(latest['config']),
            latest['summary'],
            latest['policy'],
            latest['comparison'],
            latest['operations'],
        )
        latest['source'] = 'latest'
        return latest
    return run_metaplanner(persist=True, viewer=viewer)
