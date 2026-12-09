"""Generate multi-channel lifelike request flows for service desk cases."""

from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from app.research.generator import ARCHETYPES, PERTURBATIONS, build_case, load_dataset
from app.research.lifelike.personas import CHANNEL_LABELS, FLOW_TEMPLATES, PERSONAS


def _pick(rng: random.Random, items: list[Any]) -> Any:
    return items[rng.randrange(len(items))]


def _voice_script(persona: dict[str, Any], case: dict[str, Any], rng: random.Random) -> str:
    title = case.get('title') or 'проблема с IT'
    dept = case.get('department') or persona['department']
    openers = {
        'formal': f'Здравствуйте, меня зовут {persona["short"]}, {persona["role"]}, подразделение {dept}.',
        'urgent': f'Алло, это {persona["short"]}, {dept}, очень срочно!',
        'colloquial': f'Добрый день, это {persona["name"].split()[0]}, из {dept}.',
        'brief': f'{persona["short"]}, {dept}.',
        'technical': f'Инженер {persona["short"]}, {dept}. Кратко по симптомам.',
    }
    middles = [
        f'Проблема такая: {title}.',
        f'Суть обращения: {case.get("description", title)}',
        f'Не работает: {title}. Уже около часа.',
    ]
    closers = [
        f'Затронуто примерно {case.get("impacted_users", 1)} сотрудников. Перезвоните на {persona["phone"]}.',
        f'Нужна помощь сегодня. Контакт {persona["phone"]}.',
        f'Жду обратной связи. {persona["email"]}.',
    ]
    style = persona.get('style', 'formal')
    return ' '.join(
        [
            openers.get(style, openers['formal']),
            _pick(rng, middles),
            _pick(rng, closers),
        ]
    )


def _email_body(persona: dict[str, Any], case: dict[str, Any]) -> str:
    return (
        f'Кому: servicedesk@corp.example\n'
        f'От: {persona["email"]}\n'
        f'Тема: {case.get("title")}\n\n'
        f'Коллеги, добрый день.\n\n'
        f'{case.get("description")}\n\n'
        f'Подразделение: {case.get("department") or persona["department"]}\n'
        f'Затронуто пользователей: {case.get("impacted_users", 1)}\n'
        f'Контакт: {persona["phone"]}\n\n'
        f'С уважением,\n{persona["name"]}\n{persona["role"]}'
    )


def _portal_text(persona: dict[str, Any], case: dict[str, Any], rng: random.Random) -> str:
    variants = [
        case.get('description', ''),
        f'{case.get("description", "")} Локация: {case.get("location") or "офис"}. Заявитель {persona["short"]}.',
        f'Кратко: {case.get("title")}. Детали: {case.get("description")}',
    ]
    return _pick(rng, variants)


def _scan_text(persona: dict[str, Any], case: dict[str, Any]) -> str:
    """Formal RU service-desk application (OCR ground truth, grammar-ready)."""
    title = (case.get('title') or 'Обращение в IT-службу').strip().rstrip('.')
    desc = (case.get('description') or '').split('[Вложение]')[0].strip()
    dept = case.get('department') or persona.get('department') or '—'
    return (
        f'ЗАЯВКА В IT-СЛУЖБУ\n'
        f'Регистрационный номер: {case.get("id", "")}\n'
        f'Дата: {case.get("period_date", "")}\n'
        f'ФИО заявителя: {persona["name"]}\n'
        f'Подразделение: {dept}\n'
        f'Контактный телефон: {persona["phone"]}\n'
        f'\n'
        f'Тема: {title}\n'
        f'\n'
        f'Описание проблемы:\n'
        f'{desc}\n'
        f'\n'
        f'Количество затронутых пользователей: {case.get("impacted_users", 1)}\n'
        f'\n'
        f'Прошу принять заявку в работу и сообщить о результате.\n'
        f'\n'
        f'Подпись заявителя: _________________ / {persona.get("short") or persona["name"].split()[0]} /\n'
        f'Отметка IT-службы: _________________'
    )


def _chat_thread(persona: dict[str, Any], case: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {'role': 'user', 'text': f'Привет, у нас {case.get("title", "сбой").lower()}'},
        {'role': 'agent', 'text': 'Добрый день! Уточните, сколько пользователей затронуто и с какого времени?'},
        {
            'role': 'user',
            'text': (
                f'С {case.get("period_date", "утра")}, примерно {case.get("impacted_users", 1)} чел. '
                f'{case.get("description", "")}'
            ),
        },
        {'role': 'agent', 'text': 'Создаю заявку и эскалирую. Номер пришлю в портал.'},
    ]


def build_request_flow(
    case: dict[str, Any],
    *,
    seed: int = 42,
    flow_key: str | None = None,
) -> dict[str, Any]:
    """Attach multi-channel narrative flow to an existing research case."""
    digest = int(hashlib.md5(f'{seed}:{case.get("id")}'.encode('utf-8')).hexdigest()[:8], 16)
    rng = random.Random(digest)
    persona = _pick(rng, PERSONAS)
    template = next((t for t in FLOW_TEMPLATES if t['key'] == flow_key), None) if flow_key else _pick(rng, FLOW_TEMPLATES)

    # Prefer media-related flows for attachment perturbations
    pert = case.get('perturbation_type') or 'baseline'
    if pert == 'attachment_image_printed':
        template = next(t for t in FLOW_TEMPLATES if t['key'] in {'scan_only', 'portal_then_scan', 'walkin_scan'})
        if rng.random() < 0.5:
            template = next(t for t in FLOW_TEMPLATES if t['key'] == 'portal_then_scan')
    elif pert == 'attachment_image_handwritten':
        template = next(t for t in FLOW_TEMPLATES if t['key'] in {'handwritten_only', 'email_scan_voice'})
    elif pert == 'attachment_voice':
        template = next(t for t in FLOW_TEMPLATES if t['key'] in {'voice_only_stress', 'voice_then_portal'})

    base_time = datetime.fromisoformat(str(case.get('period_date', '2026-01-15')) + 'T09:15:00+00:00')
    events: list[dict[str, Any]] = []
    t = base_time

    for idx, channel in enumerate(template['channels']):
        t = t + timedelta(minutes=rng.randint(3, 45) if idx else 0)
        event: dict[str, Any] = {
            'seq': idx + 1,
            'channel': channel,
            'channel_label': CHANNEL_LABELS.get(channel, channel),
            'ts': t.isoformat(),
            'persona': persona['short'],
        }
        if channel == 'voice':
            event['kind'] = 'audio'
            event['transcript'] = _voice_script(persona, case, rng)
            event['tts_text'] = event['transcript']
            # Qwen3-TTS VoiceDesign speech prompt (per speaker)
            event['voice_instruct'] = persona.get('voice_instruct') or persona.get('style')
            event['voice_style'] = persona.get('style')
            event['speaker_name'] = persona.get('name')
        elif channel == 'email':
            event['kind'] = 'email'
            event['body'] = _email_body(persona, case)
            event['expected_ocr'] = event['body']
        elif channel in {'scan_printed', 'scan_handwritten'}:
            event['kind'] = 'image'
            event['scan_style'] = 'printed' if channel == 'scan_printed' else 'handwritten'
            event['expected_ocr'] = _scan_text(persona, case)
            event['comfy_prompt'] = (
                f'photorealistic scanned office form on paper, Russian language, service desk request, '
                f'header ЗАЯВКА В IT-СЛУЖБУ, name {persona["name"]}, department {persona["department"]}, '
                f'text: {case.get("title")}. {case.get("description")[:180]}, '
                f'{"crisp laser print" if channel == "scan_printed" else "blue ballpoint handwriting on yellow notepad"}, '
                f'scanner skew slight noise dust, documentary photography'
            )
        elif channel == 'chat':
            event['kind'] = 'chat'
            event['thread'] = _chat_thread(persona, case)
        elif channel == 'walk_in':
            event['kind'] = 'note'
            event['text'] = (
                f'Оператор зафиксировал личное обращение: {persona["name"]}, {persona["role"]}. '
                f'{case.get("description")}'
            )
        else:  # portal
            event['kind'] = 'portal'
            event['text'] = _portal_text(persona, case, rng)

        events.append(event)

    # Primary intake fields derived from last "richest" event
    primary_text = case.get('description') or ''
    for event in reversed(events):
        if event.get('transcript'):
            primary_text = event['transcript']
            break
        if event.get('expected_ocr'):
            primary_text = event['expected_ocr']
            break
        if event.get('text'):
            primary_text = event['text']
            break
        if event.get('body'):
            primary_text = event['body']
            break

    return {
        'flow_key': template['key'],
        'flow_narrative': template['narrative'],
        'persona': persona,
        'events': events,
        'primary_intake_text': primary_text,
        'channel_sequence': [e['channel'] for e in events],
        'generated_at': datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }


def enrich_dataset_with_flows(
    dataset: list[dict[str, Any]] | None = None,
    *,
    seed: int = 42,
) -> list[dict[str, Any]]:
    cases = dataset if dataset is not None else load_dataset()
    enriched: list[dict[str, Any]] = []
    for case in cases:
        flow = build_request_flow(case, seed=seed)
        row = {
            **case,
            'reporter': flow['persona']['name'],
            'department': case.get('department') or flow['persona']['department'],
            'request_flow': flow,
            # Prefer narrative text for triage when attachment-only
            'description': case.get('description') or flow['primary_intake_text'][:2000],
        }
        enriched.append(row)
    return enriched


def generate_lifelike_cases(
    *,
    seed: int = 42,
    variants_per_flow: int = 1,
    archetypes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Generate expanded cases with explicit multi-channel flows (beyond classic 360 grid)."""
    rng = random.Random(seed)
    arch = archetypes or ARCHETYPES
    cases: list[dict[str, Any]] = []
    index = 0
    for archetype in arch:
        for flow in FLOW_TEMPLATES:
            for v in range(variants_per_flow):
                # Mix baseline + one stress perturbation
                pert = 'baseline' if v == 0 else _pick(rng, [p for p in PERTURBATIONS if p != 'baseline'])
                case = build_case(
                    archetype,
                    pert,
                    variant=index + v,
                    seed=seed,
                )
                case['id'] = f"life_{archetype['key']}_{flow['key']}_{v:02d}"
                flow_payload = build_request_flow(case, seed=seed + index, flow_key=flow['key'])
                case['reporter'] = flow_payload['persona']['name']
                case['department'] = case.get('department') or flow_payload['persona']['department']
                case['request_flow'] = flow_payload
                case['source_channel'] = flow_payload['channel_sequence'][0]
                # If flow is media-first, align perturbation for media pipeline
                if flow['key'] in {'scan_only', 'portal_then_scan', 'walkin_scan'} and pert == 'baseline':
                    case['perturbation_type'] = 'attachment_image_printed'
                elif flow['key'] == 'handwritten_only':
                    case['perturbation_type'] = 'attachment_image_handwritten'
                elif flow['key'] in {'voice_only_stress', 'voice_then_portal'}:
                    case['perturbation_type'] = 'attachment_voice'
                cases.append(case)
                index += 1
    return cases
