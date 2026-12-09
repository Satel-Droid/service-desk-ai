"""Клиент OpenAI-совместимого LLM API (chat completions и embeddings).

Конфигурация берётся из ``LLM_API_KEY`` / ``LLM_API_BASE`` / ``LLM_MODEL`` или из файла
``access.dat`` (путь — ``LLM_ACCESS_DAT_PATH``; формат — JSON с полями apiKey, baseURL, model
или свободный текст). Ключ никогда не логируется.

Основные функции:
* ``enrich_assessment`` — объяснение решения и следующий шаг с цитатами из базы знаний;
* ``answer_with_citations`` — ответ в «диалоге с базой знаний»;
* ``embed_texts`` — эмбеддинги для RAG.
При отсутствии ключа или ошибке сети возвращается детерминированный ``_fallback``.
"""
from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMRuntimeConfig:
    api_key: str
    base_url: str
    model: str
    temperature: float
    top_p: float
    frequency_penalty: float
    presence_penalty: float
    max_tokens: int
    timeout: float
    embedding_model: str


def _default_access_dat_path() -> Path:
    return Path(__file__).resolve().parents[2] / 'access.dat'


def _read_access_dat(path: Path) -> dict[str, str | None] | None:
    if not path.exists():
        return None

    raw = path.read_text(encoding='utf-8').strip()
    if not raw:
        return None

    if raw.startswith('{'):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {}
        return {
            'api_key': parsed.get('apiKey') or parsed.get('key') or parsed.get('OPENAI_API_KEY'),
            'base_url': parsed.get('baseURL') or parsed.get('baseUrl') or parsed.get('OPENAI_BASE_URL'),
            'model': parsed.get('model') or parsed.get('OPENAI_MODEL'),
        }

    api_key = None
    base_url = None
    model = None

    for line in raw.splitlines():
        if not api_key:
            key_match = re.search(r'sk-[a-zA-Z0-9_-]+', line)
            if key_match:
                api_key = key_match.group(0)
        if not base_url:
            url_match = re.search(r'https?://\S+', line)
            if url_match:
                base_url = url_match.group(0)
        if not model:
            model_match = re.search(r"model\s*=\s*['\"]?([\w.-]+)['\"]?", line)
            if model_match:
                model = model_match.group(1)
            else:
                fallback = re.search(r'gpt-[\w.-]+', line)
                if fallback:
                    model = fallback.group(0)

    return {
        'api_key': api_key,
        'base_url': base_url,
        'model': model,
    }


# Приоритет источников конфигурации: переменные окружения → access.dat → значения по умолчанию.
def _resolve_runtime_config() -> LLMRuntimeConfig | None:
    access_dat_path = Path(
        settings.llm_access_dat_path or os.getenv('ACCESS_DAT_PATH') or _default_access_dat_path()
    )
    access_dat = _read_access_dat(access_dat_path)

    api_key = settings.llm_api_key or (access_dat and access_dat.get('api_key'))
    base_url = settings.llm_api_base or (access_dat and access_dat.get('base_url')) or 'https://api.openai.com/v1'
    model = settings.llm_model or (access_dat and access_dat.get('model')) or 'gpt-4o-mini'

    if not api_key:
        return None

    return LLMRuntimeConfig(
        api_key=api_key,
        base_url=base_url.rstrip('/'),
        model=model,
        temperature=settings.llm_temperature,
        top_p=settings.llm_top_p,
        frequency_penalty=settings.llm_frequency_penalty,
        presence_penalty=settings.llm_presence_penalty,
        max_tokens=settings.llm_max_tokens,
        timeout=settings.llm_timeout_seconds,
        embedding_model=settings.rag_embedding_model,
    )


def llm_status() -> dict[str, Any]:
    cfg = _resolve_runtime_config()
    if not cfg:
        return {
            'configured': False,
            'base_url': settings.llm_api_base or 'https://api.openai.com/v1',
            'model': settings.llm_model or 'gpt-4o-mini',
            'auth_source': 'fallback',
        }

    source = 'env'
    if not settings.llm_api_key and settings.llm_access_dat_path:
        source = 'access.dat'
    elif not settings.llm_api_key:
        source = 'access.dat:auto'

    return {
        'configured': True,
        'base_url': cfg.base_url,
        'model': cfg.model,
        'auth_source': source,
        'timeout': cfg.timeout,
        'embedding_model': cfg.embedding_model,
    }


def _chat_completions_url(base_url: str) -> str:
    normalized = base_url.rstrip('/')
    if normalized.endswith('/chat/completions'):
        return normalized
    return f'{normalized}/chat/completions'


def _embeddings_url(base_url: str) -> str:
    normalized = base_url.rstrip('/')
    if normalized.endswith('/embeddings'):
        return normalized
    return f'{normalized}/embeddings'

def embed_texts(texts: list[str], *, model: str | None = None) -> list[list[float]] | None:
    cfg = _resolve_runtime_config()
    if not cfg or not texts:
        return None

    try:
        with httpx.Client(timeout=cfg.timeout, trust_env=False) as client:
            response = client.post(
                _embeddings_url(cfg.base_url),
                headers={
                    'Authorization': f'Bearer {cfg.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': model or cfg.embedding_model,
                    'input': texts,
                },
            )
            response.raise_for_status()
            payload = response.json()
            return [item['embedding'] for item in payload.get('data', [])]
    except Exception:
        return None


_CATEGORY_PLAYBOOKS: dict[str, dict[str, str]] = {
    'Сетевая инфраструктура': {
        'explanation': 'Сетевой инцидент: проверьте VPN-шлюз, маршруты и масштаб влияния по подразделениям.',
        'next_step': 'Сверить доступность шлюза и split-tunnel, затем эскалировать сетевым администраторам.',
    },
    'Управление доступом': {
        'explanation': 'Запрос по IAM: требуется верификация личности и проверка MFA/ролей.',
        'next_step': 'Подтвердить заявителя, сбросить пароль или выдать временный bypass с TTL.',
    },
    'Периферийное оборудование': {
        'explanation': 'Проблема периферии: оцените драйвер, расходники и локальную очередь печати.',
        'next_step': 'Проверить спулер и настройки устройства, при необходимости заменить расходник.',
    },
    'Рабочее место пользователя': {
        'explanation': 'Инцидент рабочего места: зафиксируйте симптом BSOD/загрузки и последние изменения.',
        'next_step': 'Собрать код ошибки, откатить последнее обновление или перевести на резервное устройство.',
    },
    'Корпоративные коммуникации': {
        'explanation': 'Проблема бизнес-приложения или почты: оцените массовость и связь с релизом.',
        'next_step': 'Проверить статус сервиса и журнал приложения, эскалировать владельцу системы.',
    },
    'Инцидент ИБ': {
        'explanation': 'Подозрение на ИБ: изолируйте объект, не переходите по ссылкам, сохраните артефакты.',
        'next_step': 'Передать в SOC/ИБ с заголовками письма или хешем файла.',
    },
    'Общие вопросы': {
        'explanation': 'Контекст недостаточен для уверенной автоклассификации.',
        'next_step': 'Запросить уточнение симптомов, подразделение и число затронутых пользователей.',
    },
}

# Keyword overlays make offline recommendations non-homogeneous across similar categories.
_KEYWORD_PLAYBOOKS: list[tuple[tuple[str, ...], dict[str, str]]] = [
    (
        ('vpn', 'впн'),
        {
            'explanation': 'Сценарий VPN: вероятна проблема шлюза, сертификата или split-tunnel на филиале.',
            'next_step': 'Проверить health VPN-gateway, сертификаты и доступ к 1С/файловым шарам через туннель.',
        },
    ),
    (
        ('wi-fi', 'wifi', 'wi fi', 'беспровод'),
        {
            'explanation': 'Сценарий Wi-Fi: локальный AP/контроллер или перегрузка канала в зоне.',
            'next_step': 'Снять quantenna/RSSI клиента, перезапустить AP зоны и проверить DHCP lease.',
        },
    ),
    (
        ('принтер', 'печат', 'этикет'),
        {
            'explanation': 'Сценарий печати: драйвер, спулер, расходники или сетевой порт принтера.',
            'next_step': 'Очистить очередь печати, проверить toner/labels и сетевую доступность принтера.',
        },
    ),
    (
        ('bsod', 'синий экран', 'не загруж'),
        {
            'explanation': 'Сценарий рабочего места: сбой ОС/драйвера, нужен код STOP и точка восстановления.',
            'next_step': 'Зафиксировать STOP-код, запустить chkdsk/sfc в safe mode или выдать hot-swap ПК.',
        },
    ),
    (
        ('фишинг', 'phishing', 'подозрительн', 'malware'),
        {
            'explanation': 'Сценарий ИБ: фишинг/вредонос — приоритет изоляции и сохранения артефактов.',
            'next_step': 'Изолировать хост/ящик, сохранить headers/eml, создать тикет SOC без открытия вложений.',
        },
    ),
    (
        ('1с', '1c', 'crm'),
        {
            'explanation': 'Сценарий бизнес-системы: деградация 1С/CRM после релиза или блокировка сеансов.',
            'next_step': 'Сверить статус кластера приложений, блокировки и окно релиза с владельцем системы.',
        },
    ),
    (
        ('парол', 'mfa', 'доступ', 'учетн', 'учётн'),
        {
            'explanation': 'Сценарий доступа: сброс учётных данных / MFA с контролем личности.',
            'next_step': 'Верифицировать личность по HR-процедуре, сбросить пароль и перевыпустить MFA.',
        },
    ),
    (
        ('outlook', 'почт', 'exchange', 'mail'),
        {
            'explanation': 'Сценарий почты: клиент Outlook/Exchange, квота или сбой профиля.',
            'next_step': 'Проверить квоту ящика, OST/профиль и статус Exchange; при массовости — эскалация messaging.',
        },
    ),
]


def _resolve_playbook(ticket: dict, category: str) -> dict[str, str]:
    text = f"{ticket.get('title', '')} {ticket.get('description', '')}".lower()
    for keys, playbook in _KEYWORD_PLAYBOOKS:
        if any(key in text for key in keys):
            return playbook
    return _CATEGORY_PLAYBOOKS.get(category, _CATEGORY_PLAYBOOKS['Общие вопросы'])


# Офлайн-режим: объяснение и следующий шаг строятся по плейбукам без обращения к LLM.
def _fallback(ticket: dict, draft: dict, *, reason: str, knowledge_context: dict[str, Any] | None = None) -> dict:
    priority = draft['priority']
    group = draft['assigned_group']
    category = draft['category']
    impact = ticket.get('impacted_users', 1)
    citations = knowledge_context.get('citations', []) if knowledge_context else []
    grounding_status = knowledge_context.get('grounding_status', 'no_context') if knowledge_context else 'no_context'
    playbook = _resolve_playbook(ticket, category)
    title_hint = ticket.get('title', '')[:48]
    channel = str(ticket.get('source_channel') or '')

    explanation = (
        f"{draft['explanation']}. {playbook['explanation']} "
        f"Приоритет «{priority}», группа «{group}», влияние на {impact} польз."
    )
    desc_l = str(ticket.get('description', '')).lower()
    if channel in {'scan', 'voice', 'attachment'} or 'ocr' in desc_l or 'транскрипт' in desc_l or '[вложение]' in desc_l:
        explanation += ' Учтён текст вложения (OCR/транскрипт) — сверьте качество распознавания.'
    if citations:
        lead = citations[0]
        if lead.get('trust_level') == 'external' or str(lead.get('source', '')).startswith('external'):
            explanation += f" Дополнен внешним справочником: «{lead['title']}»."
            if grounding_status in {'no_context', 'catalog', 'lexical_only'}:
                grounding_status = 'external_live' if lead.get('live') else 'external_supplement'
        else:
            explanation += f" Основание из БЗ: «{lead['title']}»."
            if grounding_status in {'no_context', 'catalog'}:
                grounding_status = 'internal'

    next_step = playbook['next_step']
    if citations and citations[0].get('trust_level') != 'external':
        next_step = f"Свериться с «{citations[0]['title']}», затем {next_step[:1].lower() + next_step[1:]}"
    elif citations and (citations[0].get('trust_level') == 'external' or str(citations[0].get('source', '')).startswith('external')):
        next_step = f"Проверить внешний источник «{citations[0]['title']}», затем {next_step[:1].lower() + next_step[1:]}"
    next_step = f"[{title_hint}] {next_step}"

    return {
        'source': f'fallback:{reason}',
        'explanation': explanation,
        'next_step': next_step,
        'grounding_status': grounding_status,
        'retrieval_query': knowledge_context.get('query', '') if knowledge_context else '',
        'citations': citations,
        'fallback_reason': reason,
        'playbook_category': category,
    }


def _dialog_fallback(
    question: str,
    citations: list[dict[str, Any]],
    *,
    reason: str,
) -> dict[str, Any]:
    if not citations:
        answer = (
            'По текущему вопросу в доступных материалах не найдено релевантных фрагментов. '
            'Уточните формулировку, источник или категорию.'
        )
        return {
            'source': f'fallback:{reason}',
            'answer': answer,
            'citations': [],
        }

    lead = citations[0]
    excerpt = str(lead.get('excerpt') or '').strip()
    external = lead.get('trust_level') == 'external' or str(lead.get('source', '')).startswith('external')
    parts = [
        f"{'Внешний справочник' if external else 'Материал БЗ'}: «{lead.get('title', 'Без названия')}».",
    ]
    if excerpt:
        parts.append(excerpt)
    if len(citations) > 1:
        related = ', '.join(f"«{item.get('title', 'Без названия')}»" for item in citations[1:3])
        if related:
            parts.append(f'Дополнительно: {related}.')
    if external:
        parts.append('Источник помечен как external — проверьте перед применением в продакшене.')
    elif question:
        parts.append('Ответ собран по найденным фрагментам без внешних предположений.')
    return {
        'source': f'fallback:{reason}',
        'answer': ' '.join(parts),
        'citations': citations,
    }


def answer_with_citations(
    question: str,
    citations: list[dict[str, Any]],
    *,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = _resolve_runtime_config()
    if not citations:
        return _dialog_fallback(question, citations, reason='no_context')
    if not cfg:
        return _dialog_fallback(question, citations, reason='no_api_key')

    prompt = {
        'question': question,
        'knowledge_context': citations,
        'context': context or {},
        'task': (
            'Сформируй краткий ответ для оператора service desk. '
            'Используй только факты из knowledge_context. '
            'Если информации недостаточно, скажи об этом прямо. '
            'Верни JSON с полем answer. Пиши на русском языке.'
        ),
    }

    try:
        with httpx.Client(timeout=cfg.timeout, trust_env=False) as client:
            response = client.post(
                _chat_completions_url(cfg.base_url),
                headers={
                    'Authorization': f'Bearer {cfg.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': cfg.model,
                    'messages': [
                        {
                            'role': 'system',
                            'content': (
                                'Ты отвечаешь оператору service desk по базе знаний. '
                                'Не выдумывай факты вне knowledge_context, не ссылайся на несуществующие документы '
                                'и не скрывай нехватку данных.'
                            ),
                        },
                        {
                            'role': 'user',
                            'content': json.dumps(prompt, ensure_ascii=False),
                        },
                    ],
                    'temperature': cfg.temperature,
                    'top_p': cfg.top_p,
                    'frequency_penalty': cfg.frequency_penalty,
                    'presence_penalty': cfg.presence_penalty,
                    'max_tokens': cfg.max_tokens,
                    'response_format': {'type': 'json_object'},
                },
            )
            response.raise_for_status()
            content = response.json()['choices'][0]['message']['content']
            payload = json.loads(content)
            answer = str(payload.get('answer', '')).strip()
            if not answer:
                return _dialog_fallback(question, citations, reason='empty_payload')
            return {
                'source': f'llm:{cfg.model}',
                'answer': answer,
                'citations': citations,
            }
    except json.JSONDecodeError as exc:
        # Root cause: LLM_MAX_TOKENS too low causes truncated JSON that fails to parse.
        # Fix: increase LLM_MAX_TOKENS in .env. Current value logged for diagnosis.
        logger.warning('answer_with_citations: JSON parse failed (truncated response?): %s', exc)
        return _dialog_fallback(question, citations, reason='json_parse_failed')
    except httpx.TimeoutException as exc:
        logger.warning('answer_with_citations: LLM request timed out after %ss: %s', cfg.timeout, exc)
        return _dialog_fallback(question, citations, reason='timeout')
    except Exception as exc:
        logger.warning('answer_with_citations: unexpected error: %s', exc)
        return _dialog_fallback(question, citations, reason='request_failed')


# Обогащение черновика триажа ответом LLM; при любой ошибке — детерминированный fallback.
def enrich_assessment(ticket: dict, draft: dict, knowledge_context: dict[str, Any] | None = None) -> dict:
    cfg = _resolve_runtime_config()
    citations = knowledge_context.get('citations', []) if knowledge_context else []
    grounding_status = knowledge_context.get('grounding_status', 'no_context') if knowledge_context else 'no_context'
    if not cfg:
        return _fallback(ticket, draft, reason='no_api_key', knowledge_context=knowledge_context)

    if not citations:
        return _fallback(ticket, draft, reason='no_context', knowledge_context=knowledge_context)

    prompt = {
        'ticket': {
            'title': ticket['title'],
            'description': ticket['description'],
            'department': ticket['department'],
            'impacted_users': ticket['impacted_users'],
        },
        'draft': {
            'category': draft['category'],
            'priority': draft['priority'],
            'assigned_group': draft['assigned_group'],
            'confidence': draft['confidence'],
            'needs_human_review': draft['needs_human_review'],
        },
        'knowledge_context': citations,
        'task': (
            'Сформируй краткое grounded-объяснение triage-решения и одно следующее действие для оператора. '
            'Используй только факты из knowledge_context и draft. '
            'Верни JSON с полями explanation и next_step. Пиши на русском языке.'
        ),
    }

    try:
        with httpx.Client(timeout=cfg.timeout, trust_env=False) as client:
            response = client.post(
                _chat_completions_url(cfg.base_url),
                headers={
                    'Authorization': f'Bearer {cfg.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': cfg.model,
                    'messages': [
                        {
                            'role': 'system',
                            'content': (
                                'Ты готовишь короткие, проверяемые объяснения для service desk triage. '
                                'Не выдумывай действия вне knowledge_context. Если контекста мало, опирайся на draft и формулируй консервативно.'
                            ),
                        },
                        {
                            'role': 'user',
                            'content': json.dumps(prompt, ensure_ascii=False),
                        },
                    ],
                    'temperature': cfg.temperature,
                    'top_p': cfg.top_p,
                    'frequency_penalty': cfg.frequency_penalty,
                    'presence_penalty': cfg.presence_penalty,
                    'max_tokens': cfg.max_tokens,
                    'response_format': {'type': 'json_object'},
                },
            )
            response.raise_for_status()
            content = response.json()['choices'][0]['message']['content']
            payload = json.loads(content)
            explanation = str(payload.get('explanation', '')).strip()
            next_step = str(payload.get('next_step', '')).strip()
            if not explanation or not next_step:
                return _fallback(ticket, draft, reason='empty_payload', knowledge_context=knowledge_context)
            return {
                'source': f'llm:{cfg.model}',
                'explanation': explanation,
                'next_step': next_step,
                'grounding_status': grounding_status,
                'retrieval_query': knowledge_context.get('query', ''),
                'citations': citations,
            }
    except json.JSONDecodeError as exc:
        # Root cause: same truncated JSON issue as in answer_with_citations.
        # Increase LLM_MAX_TOKENS in .env to prevent this.
        logger.warning('enrich_assessment: JSON parse failed (truncated response?): %s', exc)
        return _fallback(ticket, draft, reason='json_parse_failed', knowledge_context=knowledge_context)
    except httpx.TimeoutException as exc:
        logger.warning('enrich_assessment: LLM request timed out after %ss: %s', cfg.timeout, exc)
        return _fallback(ticket, draft, reason='timeout', knowledge_context=knowledge_context)
    except Exception as exc:
        logger.warning('enrich_assessment: unexpected error: %s', exc)
        return _fallback(ticket, draft, reason='request_failed', knowledge_context=knowledge_context)

