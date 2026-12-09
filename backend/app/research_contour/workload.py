"""Сценарий нагрузки service desk гл. 4: пресет из default_config.yaml и его модификации.

Поток заявок гл. 4 (п. 4.5) — это четыре детерминированных сценария
``arrivals_by_class`` с вероятностями, а не генератор. Генератор потока
(расширение P2 SPEC) по решению приёмки не реализуется.
"""
from __future__ import annotations

import copy
from typing import Any

PRESET_ID = 'chapter4'


def preset_payload(config_dict: dict[str, Any], workload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Сценарии и матрицы поступлений для панели «Нагрузка»."""
    applied = apply_workload(config_dict, workload) if workload else copy.deepcopy(config_dict)
    class_ids = [c['id'] for c in applied['ticket_classes']]
    class_names = {c['id']: c.get('name', c['id']) for c in applied['ticket_classes']}
    slots = list(applied['slot_labels'])
    scenarios = []
    total_p = sum(float(s['probability']) for s in applied['scenarios']) or 1.0
    expected = [0.0 for _ in slots]
    for s in applied['scenarios']:
        p = float(s['probability']) / total_p
        matrix = [[int(v) for v in s['arrivals_by_class'][cid]] for cid in class_ids]
        per_slot = [sum(matrix[c][t] for c in range(len(class_ids))) for t in range(len(slots))]
        for t in range(len(slots)):
            expected[t] += p * per_slot[t]
        scenarios.append({
            'id': s['id'],
            'probability': p,
            'matrix': matrix,
            'total': int(sum(per_slot)),
            'per_slot': per_slot,
        })
    disabled = []
    if workload:
        enabled = workload.get('enabled') or {}
        disabled = [sid for sid, on in enabled.items() if on is False]
    return {
        'preset': PRESET_ID,
        'modified': is_modified(workload),
        'class_ids': class_ids,
        'class_names': class_names,
        'slot_labels': slots,
        'scenarios': scenarios,
        'disabled': disabled,
        'expected_per_slot': expected,
        'expected_total': float(sum(expected)),
    }


def is_modified(workload: dict[str, Any] | None) -> bool:
    if not workload:
        return False
    scale = float(workload.get('scale', 1.0) or 1.0)
    if abs(scale - 1.0) > 1e-12:
        return True
    if workload.get('probabilities'):
        return True
    enabled = workload.get('enabled') or {}
    return any(v is False for v in enabled.values())


def apply_workload(config_dict: dict[str, Any], workload: dict[str, Any] | None) -> dict[str, Any]:
    """Возвращает копию конфигурации с применёнными изменениями нагрузки.

    * ``scale`` — множитель интенсивности ×0,5…×2,0, округление ``int(round())``;
    * ``probabilities`` — {scenario_id: p}, нормируются на 1 по включённым сценариям;
    * ``enabled`` — {scenario_id: bool}, выключенные сценарии исключаются.
    """
    out = copy.deepcopy(config_dict)
    if not is_modified(workload):
        return out
    scale = float(workload.get('scale', 1.0) or 1.0)
    probs = workload.get('probabilities') or {}
    enabled = workload.get('enabled') or {}
    known = {s['id'] for s in out['scenarios']}
    unknown = (set(probs) | set(enabled)) - known
    if unknown:
        raise ValueError(f"Неизвестные сценарии нагрузки: {', '.join(sorted(unknown))}")
    scenarios = [s for s in out['scenarios'] if enabled.get(s['id'], True)]
    if not scenarios:
        raise ValueError('Нужно оставить хотя бы один сценарий нагрузки.')
    for s in scenarios:
        if s['id'] in probs:
            s['probability'] = float(probs[s['id']])
        if abs(scale - 1.0) > 1e-12:
            s['arrivals_by_class'] = {
                cid: [int(round(float(v) * scale)) for v in row]
                for cid, row in s['arrivals_by_class'].items()
            }
    total = sum(float(s['probability']) for s in scenarios)
    if total <= 0:
        raise ValueError('Сумма вероятностей сценариев должна быть больше нуля.')
    for s in scenarios:
        s['probability'] = float(s['probability']) / total
    out['scenarios'] = scenarios
    return out
