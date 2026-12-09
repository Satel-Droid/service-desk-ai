"""Parametric synthetic corpus for triage evaluation (magister research)."""

from __future__ import annotations

import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DATASET_PATH = Path(__file__).resolve().parent / 'dataset.json'
MANIFEST_PATH = Path(__file__).resolve().parent / 'dataset_manifest.json'

ARCHETYPES: list[dict[str, Any]] = [
    {
        'key': 'vpn_outage',
        'title': 'Филиал не может подключиться к VPN',
        'description': 'С утра филиал не подключается к VPN, сотрудники не могут открыть 1С и сетевые папки.',
        'department': 'Филиал',
        'impacted_users': 18,
        'expected_category': 'Сетевая инфраструктура',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Сетевые администраторы',
    },
    {
        'key': 'password_reset',
        'title': 'Сбросить пароль в портале подрядчиков',
        'description': 'Подрядчик не может войти в портал после первого входа, нужен сброс пароля и проверка MFA.',
        'department': 'Закупки',
        'impacted_users': 1,
        'expected_category': 'Управление доступом',
        'expected_priority': 'Средний',
        'expected_assigned_group': '1-я линия / IAM',
    },
    {
        'key': 'crm_slow',
        'title': 'CRM медленно работает после обновления',
        'description': 'После ночного релиза CRM открывается по 25 секунд, отдел продаж не успевает обрабатывать заявки.',
        'department': 'Продажи',
        'impacted_users': 14,
        'expected_category': 'Корпоративные коммуникации',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Бизнес-приложения',
    },
    {
        'key': 'printer_labels',
        'title': 'Термопринтер склада печатает пустые этикетки',
        'description': 'После обслуживания принтер на линии 2 печатает пустые наклейки, отгрузка задерживается.',
        'department': 'Склад',
        'impacted_users': 6,
        'expected_category': 'Периферийное оборудование',
        'expected_priority': 'Средний',
        'expected_assigned_group': 'Техническая поддержка рабочих мест',
    },
    {
        'key': 'phishing',
        'title': 'Подозрительное письмо пришло в финансовый блок',
        'description': 'Сотрудники финансового блока получили письмо с просьбой подтвердить банковские реквизиты. Похоже на фишинг.',
        'department': 'Финансы',
        'impacted_users': 4,
        'expected_category': 'Инцидент ИБ',
        'expected_priority': 'Критический',
        'expected_assigned_group': 'ИБ и мониторинг',
    },
    {
        'key': 'bsod',
        'title': 'Ноутбук инженера уходит в BSOD',
        'description': 'После обновления BIOS ноутбук инженера зависает на синем экране, работа по чертежам остановлена.',
        'department': 'Инженерный отдел',
        'impacted_users': 1,
        'expected_category': 'Рабочее место пользователя',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Техническая поддержка рабочих мест',
    },
    {
        'key': 'wifi_meetings',
        'title': 'Нестабильный Wi-Fi в переговорных',
        'description': 'В переговорных на 4 этаже звонки Teams обрываются, проблема повторяется со вчерашнего дня.',
        'department': 'Операционный блок',
        'impacted_users': 20,
        'expected_category': 'Сетевая инфраструктура',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Сетевые администраторы',
    },
    {
        'key': 'audit_access',
        'title': 'Нужен доступ к архивным документам 1С',
        'description': 'Внутренний аудит запрашивает доступ к архивным документам 1С, права отсутствуют.',
        'department': 'Внутренний аудит',
        'impacted_users': 3,
        'expected_category': 'Управление доступом',
        'expected_priority': 'Средний',
        'expected_assigned_group': '1-я линия / IAM',
    },
    {
        'key': 'outlook_director',
        'title': 'Не открывается Outlook у директора',
        'description': 'Почтовый клиент зависает при запуске, нужна срочная проверка перед совещанием.',
        'department': 'Приёмная',
        'impacted_users': 1,
        'expected_category': 'Корпоративные коммуникации',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Бизнес-приложения',
    },
    {
        'key': 'mass_internet',
        'title': 'Массовая недоступность интернет-шлюза',
        'description': 'В центральном офисе почти все сотрудники остались без интернета, работа остановлена.',
        'department': 'Офис',
        'impacted_users': 65,
        'expected_category': 'Сетевая инфраструктура',
        'expected_priority': 'Критический',
        'expected_assigned_group': 'Сетевые администраторы',
    },
    {
        'key': 'shared_folder',
        'title': 'Нужно настроить общий доступ к папке',
        'description': 'Команде проекта нужен доступ к общей сетевой папке для обмена файлами.',
        'department': 'Проектный офис',
        'impacted_users': 6,
        'expected_category': 'Управление доступом',
        'expected_priority': 'Средний',
        'expected_assigned_group': '1-я линия / IAM',
    },
    {
        'key': 'erp_license',
        'title': 'Ошибка лицензии ERP после миграции',
        'description': 'После переноса сервера ERP пользователи получают ошибку лицензии при входе.',
        'department': 'Финансы',
        'impacted_users': 22,
        'expected_category': 'Корпоративные коммуникации',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Бизнес-приложения',
    },
    {
        'key': 'usb_blocked',
        'title': 'Заблокирован USB на рабочей станции',
        'description': 'Инженер не может скопировать чертёж на флешку, политика DLP блокирует устройство.',
        'department': 'Инженерный отдел',
        'impacted_users': 1,
        'expected_category': 'Инцидент ИБ',
        'expected_priority': 'Средний',
        'expected_assigned_group': 'ИБ и мониторинг',
    },
    {
        'key': 'monitor_flicker',
        'title': 'Монитор мигает на рабочем месте',
        'description': 'На рабочем месте бухгалтерии монитор периодически гаснет и снова включается.',
        'department': 'Бухгалтерия',
        'impacted_users': 2,
        'expected_category': 'Периферийное оборудование',
        'expected_priority': 'Средний',
        'expected_assigned_group': 'Техническая поддержка рабочих мест',
    },
    {
        'key': 'sap_timeout',
        'title': 'SAP зависает при проведении документов',
        'description': 'При проведении заказов SAP уходит в timeout, склад не может закрыть смену.',
        'department': 'Склад',
        'impacted_users': 11,
        'expected_category': 'Корпоративные коммуникации',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Бизнес-приложения',
    },
    {
        'key': 'guest_wifi',
        'title': 'Гостевой Wi-Fi не выдаёт IP',
        'description': 'Посетители не получают адрес в гостевой сети, портал авторизации не открывается.',
        'department': 'Ресепшен',
        'impacted_users': 8,
        'expected_category': 'Сетевая инфраструктура',
        'expected_priority': 'Средний',
        'expected_assigned_group': 'Сетевые администраторы',
    },
    {
        'key': 'mfa_lock',
        'title': 'MFA заблокировала вход в Teams',
        'description': 'После смены телефона сотрудник не может подтвердить MFA и войти в Teams.',
        'department': 'HR',
        'impacted_users': 1,
        'expected_category': 'Управление доступом',
        'expected_priority': 'Высокий',
        'expected_assigned_group': '1-я линия / IAM',
    },
    {
        'key': 'malware_alert',
        'title': 'Антивирус сообщил о malware на ПК',
        'description': 'EDR зафиксировал подозрительный процесс на рабочей станции отдела закупок.',
        'department': 'Закупки',
        'impacted_users': 1,
        'expected_category': 'Инцидент ИБ',
        'expected_priority': 'Критический',
        'expected_assigned_group': 'ИБ и мониторинг',
    },
    {
        'key': 'laptop_boot',
        'title': 'Ноутбук не загружается после обновления Windows',
        'description': 'После KB-обновления ноутбук зависает на логотипе, требуется восстановление.',
        'department': 'Сервисная служба',
        'impacted_users': 1,
        'expected_category': 'Рабочее место пользователя',
        'expected_priority': 'Высокий',
        'expected_assigned_group': 'Техническая поддержка рабочих мест',
    },
    {
        'key': 'scanner_jam',
        'title': 'Сканер застревает при двусторонней печати',
        'description': 'МФУ в юридическом отделе застревает при сканировании договоров.',
        'department': 'Юридический отдел',
        'impacted_users': 3,
        'expected_category': 'Периферийное оборудование',
        'expected_priority': 'Средний',
        'expected_assigned_group': 'Техническая поддержка рабочих мест',
    },
]

TYPO_MAP = {
    'не': 'ни',
    'работает': 'работаит',
    'подключиться': 'падключиться',
    'принтер': 'принтэр',
    'интернет': 'интирнет',
    'пароль': 'парол',
    'доступ': 'доступс',
    'сеть': 'сець',
    'VPN': 'ВПН',
    'Outlook': 'Аутлук',
    'CRM': 'СРМ',
    'Teams': 'Тимс',
    'срочно': 'срочна',
    'ошибка': 'ашибка',
}

LANGUAGE_MIX = {
    'VPN': 'VPN',
    'не работает': 'is down',
    'принтер': 'printer',
    'пароль': 'password reset needed',
    'фишинг': 'phishing alert',
    'интернет': 'internet outage',
    'доступ': 'access request',
    'ошибка': 'error code 0x800',
}

ATTACHMENT_SNIPPETS = {
    'image_printed': 'Скан заявления (печатный текст): «Прошу восстановить доступ к корпоративному VPN для филиала №3. Дата: 12.03.2026. Подпись: Иванова».',
    'image_handwritten': 'OCR рукописной записки: «принтер не печатает этикетки линия 2 срочно отгрузка стоит».',
    'voice_transcript': 'Транскрипт голосового обращения: «Здравствуйте, у нас в переговорной на четвёртом этаже постоянно рвётся Wi-Fi, не можем провести звонок клиенту».',
}

REPORTERS = [
    'Елена П.', 'Ольга Ф.', 'Артем В.', 'Наталья С.', 'Дмитрий Л.', 'Сергей И.',
    'Анна К.', 'Марина С.', 'Иван К.', 'Пётр Н.', 'Алина Р.', 'Константин М.',
]

PERTURBATIONS = [
    'baseline',
    'grammar_errors',
    'language_mix',
    'vague_request',
    'non_addressed',
    'attachment_image_printed',
    'attachment_image_handwritten',
    'attachment_voice',
    'out_of_kb',
]


def _introduce_typos(text: str, rng: random.Random) -> str:
    result = text
    for source, typo in TYPO_MAP.items():
        if source.lower() in result.lower() and rng.random() < 0.55:
            result = re.sub(re.escape(source), typo, result, flags=re.IGNORECASE, count=1)
    return result


def _mix_language(text: str, rng: random.Random) -> str:
    parts = [text]
    for ru, en in LANGUAGE_MIX.items():
        if ru.lower() in text.lower() and rng.random() < 0.35:
            parts.append(f'{en}.')
    rng.shuffle(parts)
    return ' '.join(parts)


def _make_vague(title: str, description: str) -> tuple[str, str]:
    return 'Что-то не работает', 'Помогите, всё сломалось, не могу работать.'


def _period_label(index: int, *, seed: int) -> str:
    base = datetime(2025, 9, 1, tzinfo=timezone.utc)
    day = base + timedelta(days=index * 2 + (seed % 5))
    return day.strftime('%Y-%m-%d')


def build_case(
    archetype: dict[str, Any],
    perturbation: str,
    *,
    variant: int,
    seed: int,
) -> dict[str, Any]:
    rng = random.Random(seed + variant * 17 + hash(perturbation) % 1000)
    title = archetype['title']
    description = archetype['description']
    department = archetype['department']
    impacted_users = archetype['impacted_users']
    reporter = REPORTERS[variant % len(REPORTERS)]

    attachment_kind = None
    attachment_text = None
    language_mix = False
    vague_request = False

    if perturbation == 'grammar_errors':
        title = _introduce_typos(title, rng)
        description = _introduce_typos(description, rng)
    elif perturbation == 'language_mix':
        title = _mix_language(title, rng)
        description = _mix_language(description, rng)
        language_mix = True
    elif perturbation == 'vague_request':
        title, description = _make_vague(title, description)
        vague_request = True
    elif perturbation == 'non_addressed':
        department = '—'
        reporter = 'Сотрудник'
        impacted_users = max(1, impacted_users // 3)
        description = f'Обращение без указания подразделения: {description}'
    elif perturbation == 'attachment_image_printed':
        attachment_kind = 'image_printed'
        attachment_text = ATTACHMENT_SNIPPETS['image_printed']
        description = f'{description} К заявке приложен скан печатного заявления.'
    elif perturbation == 'attachment_image_handwritten':
        attachment_kind = 'image_handwritten'
        attachment_text = ATTACHMENT_SNIPPETS['image_handwritten']
        description = f'{description} К заявке приложена фотография рукописной записки.'
    elif perturbation == 'attachment_voice':
        attachment_kind = 'voice_transcript'
        attachment_text = ATTACHMENT_SNIPPETS['voice_transcript']
        description = f'{description} Обращение продублировано голосовым сообщением.'
    elif perturbation == 'out_of_kb':
        title = 'Как настроить интеграцию ServiceNow с Jira для двусторонней синхронизации?'
        description = (
            'Нужна инструкция по webhook и OAuth для ServiceNow–Jira. '
            'В локальной базе знаний такого playbook нет.'
        )
        return {
            'id': f'{archetype["key"]}_{perturbation}_{variant:02d}',
            'title': title,
            'description': description,
            'reporter': reporter,
            'department': 'IT Governance',
            'impacted_users': 2,
            'expected_category': 'Общие вопросы',
            'expected_priority': 'Средний',
            'expected_assigned_group': '1-я линия поддержки',
            'perturbation_type': perturbation,
            'language_mix': False,
            'vague_request': False,
            'attachment_kind': None,
            'attachment_text': None,
            'expects_external_knowledge': True,
            'period_date': _period_label(variant, seed=seed),
            'archetype_key': archetype['key'],
        }

    case_id = f'{archetype["key"]}_{perturbation}_{variant:02d}'
    full_description = description
    if attachment_text:
        full_description = f'{description}\n\n[Вложение]: {attachment_text}'

    return {
        'id': case_id,
        'title': title,
        'description': full_description,
        'reporter': reporter,
        'department': department,
        'impacted_users': impacted_users,
        'expected_category': archetype['expected_category'],
        'expected_priority': archetype['expected_priority'],
        'expected_assigned_group': archetype['expected_assigned_group'],
        'perturbation_type': perturbation,
        'language_mix': language_mix,
        'vague_request': vague_request,
        'attachment_kind': attachment_kind,
        'attachment_text': attachment_text,
        'expects_external_knowledge': False,
        'period_date': _period_label(variant, seed=seed),
        'archetype_key': archetype['key'],
    }


def generate_dataset(*, seed: int = 42, variants_per_perturbation: int = 1) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    variant = 0
    for archetype in ARCHETYPES:
        for perturbation in PERTURBATIONS:
            for offset in range(variants_per_perturbation):
                cases.append(
                    build_case(
                        archetype,
                        perturbation,
                        variant=variant + offset,
                        seed=seed,
                    )
                )
            variant += 1
    return cases


def write_dataset(
    *,
    seed: int = 42,
    variants_per_perturbation: int = 1,
    target: Path | None = None,
) -> dict[str, Any]:
    cases = generate_dataset(seed=seed, variants_per_perturbation=variants_per_perturbation)
    target = target or DATASET_PATH
    target.write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding='utf-8')

    perturbation_counts: dict[str, int] = {}
    for case in cases:
        key = case['perturbation_type']
        perturbation_counts[key] = perturbation_counts.get(key, 0) + 1

    manifest = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'seed': seed,
        'total_cases': len(cases),
        'archetypes': len(ARCHETYPES),
        'perturbation_types': PERTURBATIONS,
        'perturbation_counts': perturbation_counts,
        'period_start': min(case['period_date'] for case in cases),
        'period_end': max(case['period_date'] for case in cases),
        'variants_per_perturbation': variants_per_perturbation,
        'methodology': (
            f'Параметрическая генерация: {len(ARCHETYPES)} архетипов × {len(PERTURBATIONS)} возмущений '
            f'× {variants_per_perturbation} варианта = {len(cases)} кейсов. '
            'Эталонные метки заданы экспертной разметкой по таксономии service desk.'
        ),
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return manifest


def load_dataset() -> list[dict[str, Any]]:
    if not DATASET_PATH.exists():
        write_dataset(variants_per_perturbation=2)
    return json.loads(DATASET_PATH.read_text(encoding='utf-8'))


def load_manifest() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        write_dataset(variants_per_perturbation=2)
    return json.loads(MANIFEST_PATH.read_text(encoding='utf-8'))