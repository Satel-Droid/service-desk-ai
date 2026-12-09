from app.agents.llm_client import _fallback, _resolve_playbook


def test_keyword_playbooks_differ_for_vpn_vs_printer():
    vpn = _resolve_playbook(
        {'title': 'Не работает VPN на филиале', 'description': 'впн недоступен'},
        'Сетевая инфраструктура',
    )
    printer = _resolve_playbook(
        {'title': 'Принтер не печатает этикетки', 'description': 'очередь печати'},
        'Периферийное оборудование',
    )
    assert vpn['next_step'] != printer['next_step']
    assert 'VPN' in vpn['next_step'] or 'vpn' in vpn['next_step'].lower() or 'шлюз' in vpn['next_step'].lower()
    assert 'печат' in printer['next_step'].lower() or 'toner' in printer['next_step'].lower() or 'принтер' in printer['next_step'].lower()


def test_fallback_next_steps_not_identical_across_categories():
    tickets = [
        {
            'title': 'VPN down',
            'description': 'филиал не подключается к VPN',
            'impacted_users': 12,
        },
        {
            'title': 'Фишинг письмо',
            'description': 'подозрительное phishing вложение',
            'impacted_users': 1,
        },
        {
            'title': 'Сброс пароля',
            'description': 'нужен сброс пароля и MFA',
            'impacted_users': 1,
        },
    ]
    drafts = [
        {
            'category': 'Сетевая инфраструктура',
            'priority': 'Высокий',
            'assigned_group': 'Сетевые администраторы',
            'explanation': 'network',
        },
        {
            'category': 'Инцидент ИБ',
            'priority': 'Критический',
            'assigned_group': 'SOC',
            'explanation': 'security',
        },
        {
            'category': 'Управление доступом',
            'priority': 'Средний',
            'assigned_group': 'IAM',
            'explanation': 'access',
        },
    ]
    steps = [
        _fallback(ticket, draft, reason='no_api_key')['next_step']
        for ticket, draft in zip(tickets, drafts)
    ]
    assert len(set(steps)) == 3
