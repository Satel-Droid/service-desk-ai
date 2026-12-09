"""Агент триажа: правила категоризации и приоритизации по сигналам intake-агента
и числу затронутых пользователей; возвращает категорию, приоритет, уверенность и объяснение.
"""
from typing import Dict


def run(ticket: Dict, intake: Dict) -> Dict:
    text = intake['normalized_text']
    signals = intake['signals']
    impacted_users = ticket['impacted_users']

    category = 'Общие вопросы'
    priority = 'Средний'
    confidence = 0.55
    reasons = []

    if signals['mentions_access']:
        category = 'Управление доступом'
        confidence = 0.78
        reasons.append('найдены признаки проблемы доступа')

    if signals['mentions_network']:
        category = 'Сетевая инфраструктура'
        confidence = max(confidence, 0.8)
        reasons.append('найдены признаки сетевого инцидента')

    if signals['mentions_printer']:
        category = 'Периферийное оборудование'
        confidence = max(confidence, 0.72)
        reasons.append('найдены признаки проблемы с печатью')

    if signals['mentions_workstation']:
        category = 'Рабочее место пользователя'
        confidence = max(confidence, 0.74)
        reasons.append('найдены признаки неисправности рабочего места')

    if signals['mentions_mail']:
        category = 'Корпоративные коммуникации'
        confidence = max(confidence, 0.76)
        reasons.append('найдены признаки проблемы с почтой или коммуникациями')

    if signals.get('mentions_business_app') and not signals['mentions_network'] and not signals['mentions_access']:
        category = 'Корпоративные коммуникации'
        confidence = max(confidence, 0.82)
        reasons.append('обнаружены признаки проблемы бизнес-системы')

    if signals.get('mentions_security'):
        category = 'Инцидент ИБ'
        priority = 'Критический'
        confidence = max(confidence, 0.92)
        reasons.append('обнаружены признаки инцидента информационной безопасности')

    if signals['urgent_words'] or impacted_users >= 10:
        priority = 'Высокий'
        confidence = min(0.95, confidence + 0.08)
        reasons.append('обнаружены признаки срочности или затронуто много пользователей')

    if 'директор' in text or 'бухгалтерия' in text:
        priority = 'Высокий'
        confidence = min(0.95, confidence + 0.04)
        reasons.append('задействована критичная функция подразделения')

    if impacted_users >= 50:
        priority = 'Критический'
        confidence = min(0.98, confidence + 0.1)
        reasons.append('затронуто очень много пользователей')

    if signals['mass_outage']:
        priority = 'Критический'
        confidence = min(0.99, confidence + 0.08)
        reasons.append('описан массовый отказ сервиса')

    if signals.get('vague_request'):
        category = 'Общие вопросы'
        confidence = min(confidence, 0.41)
        reasons.append('обращение сформулировано неадресно, требуется уточнение')

    if signals.get('language_mix'):
        reasons.append('обнаружена смешанная RU/EN формулировка')

    if signals.get('attachment_hint'):
        reasons.append('в тексте есть признаки вложения (OCR/скан)')

    if signals.get('voice_hint'):
        reasons.append('обнаружен голосовой/transcript-контекст')

    explanation = '; '.join(reasons) if reasons else 'сработал базовый сценарий обработки'
    return {
        'category': category,
        'priority': priority,
        'confidence': round(confidence, 2),
        'explanation': explanation,
    }
