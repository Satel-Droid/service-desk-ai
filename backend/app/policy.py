"""Политика триажа: пороги и правила, при которых решение AI требует проверки человеком.

``DEFAULT_POLICY`` — значения по умолчанию; ``normalize_policy`` приводит
пользовательские настройки (``/api/settings/triage-policy``) к допустимому виду.
"""
from __future__ import annotations

from typing import Any


DEFAULT_POLICY: dict[str, Any] = {
    'auto_accept_threshold': 0.86,
    'low_data_min_description_chars': 30,
    'mandatory_review_categories': ['Инцидент ИБ'],
    'mandatory_review_priorities': ['Критический'],
}


def _normalize_string_list(values: Any) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        values = [item.strip() for item in values.split(',')]
    result: list[str] = []
    for value in values:
        text = str(value or '').strip()
        if text and text not in result:
            result.append(text)
    return result


def normalize_policy(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    raw = {**DEFAULT_POLICY, **(payload or {})}
    return {
        'auto_accept_threshold': min(max(float(raw['auto_accept_threshold']), 0.5), 0.99),
        'low_data_min_description_chars': max(int(raw['low_data_min_description_chars']), 10),
        'mandatory_review_categories': _normalize_string_list(raw.get('mandatory_review_categories')),
        'mandatory_review_priorities': _normalize_string_list(raw.get('mandatory_review_priorities')),
    }

