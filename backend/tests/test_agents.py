from pathlib import Path

from app.agents.llm_client import _chat_completions_url, _read_access_dat, enrich_assessment
from app.agents.orchestrator import run
from app.agents.sla_risk import score_ticket_risk


def test_network_ticket_goes_to_network_team():
    ticket = {
        'id': 1,
        'title': 'Не работает VPN',
        'description': 'Сотрудники не могут подключиться к VPN, срочно.',
        'reporter': 'Иван',
        'department': 'Бухгалтерия',
        'impacted_users': 12,
        'status': 'new',
        'created_at': '2026-04-03T06:00:00+00:00',
    }

    result = run(ticket)
    assert result['category'] == 'Сетевая инфраструктура'
    assert result['priority'] in {'Высокий', 'Критический'}
    assert result['assigned_group'] == 'Сетевые администраторы'
    assert result['next_step']


def test_llm_fallback_is_used_without_api_key():
    ticket = {
        'title': 'Сбросить пароль',
        'description': 'Пользователь не может войти в CRM после отпуска.',
        'department': 'Продажи',
        'impacted_users': 1,
    }
    draft = {
        'category': 'Управление доступом',
        'priority': 'Средний',
        'assigned_group': '1-я линия / IAM',
        'confidence': 0.81,
        'needs_human_review': False,
        'explanation': 'найдены признаки проблемы доступа',
    }

    result = enrich_assessment(ticket, draft)
    assert result['source'].startswith('fallback:')
    assert 'пароль' in result['next_step'].lower() or 'Подтвердить' in result['next_step']


def test_access_dat_parser_and_url_builder(tmp_path: Path):
    access_path = tmp_path / 'access.dat'
    access_path.write_text(
        'sk-TestKey_123\nhttps://llm-proxy.example.com/v1\nmodel=gpt-4o-mini',
        encoding='utf-8',
    )

    parsed = _read_access_dat(access_path)
    assert parsed['api_key'] == 'sk-TestKey_123'
    assert parsed['base_url'] == 'https://llm-proxy.example.com/v1'
    assert parsed['model'] == 'gpt-4o-mini'
    assert _chat_completions_url(parsed['base_url']) == 'https://llm-proxy.example.com/v1/chat/completions'


def test_sla_risk_for_mass_outage_is_high_or_critical():
    risk = score_ticket_risk(
        {
            'created_at': '2026-04-03T00:00:00+00:00',
            'impacted_users': 80,
            'status': 'new',
            'assignee': None,
        },
        priority='Критический',
        status='new',
        needs_human_review=True,
    )

    assert risk['sla_risk_level'] in {'high', 'critical'}
