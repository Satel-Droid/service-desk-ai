"""Агент приёма: нормализация текста заявки (опечатки, регистр) и извлечение сигналов
(упоминания сети, доступа, ИБ, оборудования, массовости и т.п.) для следующих агентов.
"""
from __future__ import annotations

import re
from typing import Dict


TYPO_NORMALIZATION = {
    'падключиться': 'подключиться',
    'работаит': 'работает',
    'принтэр': 'принтер',
    'интирнет': 'интернет',
    'парол': 'пароль',
    'доступс': 'доступ',
    'сець': 'сеть',
    'впн': 'vpn',
    'аутлук': 'outlook',
    'срм': 'crm',
    'тимс': 'teams',
    'срочна': 'срочно',
    'ашибка': 'ошибка',
    'ни ': 'не ',
}

EN_SIGNALS = {
    'vpn': 'mentions_network',
    'internet outage': 'mentions_network',
    'password reset needed': 'mentions_access',
    'phishing alert': 'mentions_security',
    'printer': 'mentions_printer',
    'error code': 'mentions_workstation',
    'access request': 'mentions_access',
    'is down': 'urgent_words',
}


def _normalize_typos(text: str) -> str:
    normalized = text
    for typo, replacement in TYPO_NORMALIZATION.items():
        normalized = re.sub(re.escape(typo), replacement, normalized, flags=re.IGNORECASE)
    return normalized


def _detect_language_mix(text: str) -> bool:
    has_cyrillic = bool(re.search(r'[а-яё]', text, flags=re.IGNORECASE))
    has_latin = bool(re.search(r'[a-z]', text, flags=re.IGNORECASE))
    return has_cyrillic and has_latin


def _is_vague(text: str) -> bool:
    tokens = text.split()
    strong_markers = ('помогите', 'сломалось', 'что-то не работает', 'всё сломалось', 'help', 'broken')
    if any(marker in text for marker in strong_markers):
        return True
    if len(tokens) < 6 and 'не работает' in text and not any(
        hint in text for hint in ('vpn', 'crm', 'принтер', 'почта', '1с', 'wi-fi', 'wifi', 'пароль', 'доступ')
    ):
        return True
    return False


def run(ticket: Dict) -> Dict:
    raw_text = f"{ticket['title']} {ticket['description']}"
    text = _normalize_typos(raw_text.lower())
    language_mix = _detect_language_mix(raw_text)
    vague_request = _is_vague(text)

    signals = {
        'mentions_printer': any(word in text for word in ['принтер', 'печать', 'картридж', 'printer', 'label']),
        'mentions_network': any(word in text for word in ['сеть', 'интернет', 'vpn', 'wi-fi', 'wifi', 'internet outage']),
        'mentions_access': any(word in text for word in ['доступ', 'логин', 'пароль', 'учетная запись', 'password', 'mfa', 'oauth']),
        'mentions_workstation': any(word in text for word in ['компьютер', 'ноутбук', 'пк', 'рабочее место', 'bsod', 'bios', 'windows']),
        'mentions_mail': any(word in text for word in ['почта', 'outlook', 'email', 'teams']),
        'mentions_business_app': any(word in text for word in ['1с', '1c', 'crm', 'erp', 'sap', 'portal', 'портал', 'servicenow', 'jira']),
        'mentions_security': any(word in text for word in ['фишинг', 'phishing', 'подозр', 'вирус', 'malware', 'security', 'edr', 'dlp']),
        'urgent_words': any(word in text for word in ['срочно', 'критично', 'не работает', 'авария', 'остановлена', 'is down']),
        'mass_outage': any(word in text for word in ['все', 'массов', 'весь офис', 'почти все']),
        'attachment_hint': '[вложение]' in text or 'ocr' in text or 'транскрипт' in text or 'скан' in text,
        'voice_hint': 'голосов' in text or 'транскрипт голосового' in text,
        'language_mix': language_mix,
        'vague_request': vague_request,
    }

    for phrase, signal_key in EN_SIGNALS.items():
        if phrase in text:
            signals[signal_key] = True

    normalized_text = ' '.join(text.split())

    return {
        'normalized_text': normalized_text,
        'signals': signals,
        'language_mix': language_mix,
        'vague_request': vague_request,
    }