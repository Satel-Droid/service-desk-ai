"""Оценка риска нарушения SLA по приоритету, возрасту заявки и статусу; даёт
«next best action» для оператора.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


PRIORITY_TO_HOURS = {
    'Низкий': 48,
    'Средний': 24,
    'Высокий': 8,
    'Критический': 4,
}


def _parse_dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        parsed = datetime.now(timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def score_ticket_risk(
    ticket: dict,
    *,
    priority: str | None,
    status: str | None,
    needs_human_review: bool,
) -> dict:
    normalized_priority = priority or 'Средний'
    normalized_status = status or ticket.get('status') or 'new'
    created_at = _parse_dt(ticket.get('created_at'))
    now = datetime.now(timezone.utc)

    due_at = _parse_dt(ticket.get('sla_due_at')) if ticket.get('sla_due_at') else None
    if not due_at or normalized_priority != ticket.get('priority'):
        due_at = created_at + timedelta(hours=PRIORITY_TO_HOURS.get(normalized_priority, 24))

    if normalized_status in {'resolved', 'closed'}:
        return {
            'sla_due_at': due_at.isoformat(),
            'sla_risk_level': 'low',
            'sla_risk_reason': 'SLA-риск погашен, заявка находится в финальной стадии.',
        }

    elapsed_ratio = max(0.0, (now - created_at).total_seconds()) / max(
        (due_at - created_at).total_seconds(),
        1,
    )

    score = 0
    reasons = [f"SLA для приоритета «{normalized_priority}» рассчитан до {due_at.strftime('%d.%m %H:%M UTC')}"]

    if normalized_priority == 'Критический':
        score += 4
        reasons.append('критический приоритет')
    elif normalized_priority == 'Высокий':
        score += 3
        reasons.append('высокий приоритет')
    elif normalized_priority == 'Средний':
        score += 1

    if ticket.get('impacted_users', 0) >= 20:
        score += 2
        reasons.append('массовое влияние на пользователей')
    elif ticket.get('impacted_users', 0) >= 8:
        score += 1
        reasons.append('затронуто несколько сотрудников')

    if not ticket.get('assignee'):
        score += 1
        reasons.append('исполнитель ещё не подтверждён')

    if needs_human_review:
        score += 1
        reasons.append('нужна ручная проверка рекомендации')

    if normalized_status == 'new':
        score += 1

    if elapsed_ratio >= 1:
        score += 4
        reasons.append('SLA уже исчерпан')
    elif elapsed_ratio >= 0.8:
        score += 3
        reasons.append('SLA близок к нарушению')
    elif elapsed_ratio >= 0.55:
        score += 2
        reasons.append('истекает больше половины SLA')

    if score >= 8:
        level = 'critical'
    elif score >= 5:
        level = 'high'
    elif score >= 3:
        level = 'medium'
    else:
        level = 'low'

    return {
        'sla_due_at': due_at.isoformat(),
        'sla_risk_level': level,
        'sla_risk_reason': '; '.join(reasons),
    }
