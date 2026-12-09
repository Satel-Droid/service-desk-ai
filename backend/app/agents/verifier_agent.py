"""Агент-верификатор: решает, нужна ли проверка человеком (низкая уверенность,
мало данных, обязательные категории/приоритеты из политики триажа).
"""
from typing import Dict

from app.policy import normalize_policy


def run(ticket: Dict, intake: Dict, triage: Dict, routing: Dict, policy_settings: dict | None = None) -> Dict:
    del intake, routing
    policy = normalize_policy(policy_settings)

    low_confidence = triage['confidence'] < policy['auto_accept_threshold']
    too_short = len(ticket['description'].strip()) < policy['low_data_min_description_chars']
    missing_data = ticket['impacted_users'] <= 0
    missing_department = len(ticket['department'].strip()) < 2
    forced_category_review = triage['category'] in policy['mandatory_review_categories']
    forced_priority_review = triage['priority'] in policy['mandatory_review_priorities']

    needs_human_review = any(
        [
            low_confidence,
            too_short,
            missing_data,
            missing_department,
            forced_category_review,
            forced_priority_review,
        ]
    )

    reasons = []
    if low_confidence:
        reasons.append('низкая уверенность AI')
    if too_short:
        reasons.append('слишком краткое описание для policy')
    if missing_data:
        reasons.append('некорректные данные по числу затронутых пользователей')
    if missing_department:
        reasons.append('не указано подразделение')
    if forced_category_review:
        reasons.append('категория требует обязательного подтверждения')
    if forced_priority_review:
        reasons.append('приоритет требует обязательного подтверждения')

    return {
        'needs_human_review': needs_human_review,
        'verification_reason': ', '.join(reasons) if reasons else 'автопроверка пройдена',
    }
