"""Базовая линия «один агент»: одна комбинированная классификация без цепочки верификатора
(используется в исследовательском сравнении режимов)."""

from __future__ import annotations

from typing import Dict

from app.agents import intake_agent


CATEGORY_RULES = [
    ('Инцидент ИБ', lambda s: s.get('mentions_security')),
    ('Сетевая инфраструктура', lambda s: s.get('mentions_network')),
    ('Управление доступом', lambda s: s.get('mentions_access')),
    ('Периферийное оборудование', lambda s: s.get('mentions_printer')),
    ('Рабочее место пользователя', lambda s: s.get('mentions_workstation')),
    ('Корпоративные коммуникации', lambda s: s.get('mentions_mail') or s.get('mentions_business_app')),
]

GROUP_BY_CATEGORY = {
    'Управление доступом': '1-я линия / IAM',
    'Сетевая инфраструктура': 'Сетевые администраторы',
    'Периферийное оборудование': 'Техническая поддержка рабочих мест',
    'Рабочее место пользователя': 'Техническая поддержка рабочих мест',
    'Корпоративные коммуникации': 'Бизнес-приложения',
    'Инцидент ИБ': 'ИБ и мониторинг',
    'Общие вопросы': '1-я линия поддержки',
}


def run(ticket: Dict) -> Dict:
    intake = intake_agent.run(ticket)
    signals = intake['signals']
    impacted_users = ticket.get('impacted_users', 1)

    category = 'Общие вопросы'
    for label, predicate in CATEGORY_RULES:
        if predicate(signals):
            category = label
            break

    priority = 'Средний'
    if signals.get('mentions_security') or impacted_users >= 50 or signals.get('mass_outage'):
        priority = 'Критический'
    elif signals.get('urgent_words') or impacted_users >= 10:
        priority = 'Высокий'

    confidence = 0.62 if category != 'Общие вопросы' else 0.48
    if intake.get('vague_request'):
        confidence = min(confidence, 0.42)

    return {
        'category': category,
        'priority': priority,
        'assigned_group': GROUP_BY_CATEGORY.get(category, '1-я линия поддержки'),
        'confidence': round(confidence, 2),
        'needs_human_review': intake.get('vague_request', False) or confidence < 0.55,
        'grounding_status': 'no_context',
        'citations': [],
        'explanation': f'single-agent: категория «{category}» по объединённым признакам intake',
        'next_step': 'Уточнить симптомы у заявителя и подтвердить маршрут вручную.' if intake.get('vague_request') else f'Передать в «{GROUP_BY_CATEGORY.get(category, "1-я линия поддержки")}».',
        'source': 'single_agent',
    }