"""Контуры разграничения сервисных служб: видимость заявок, привязки заявителей, сортировка учёток."""
from __future__ import annotations

import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _login(username: str, password: str) -> dict:
    response = client.post('/api/auth/login', json={'username': username, 'password': password})
    assert response.status_code == 200, response.text
    return {'Authorization': f"Bearer {response.json()['token']}"}


def _admin() -> dict:
    return _login('admin', os.environ['DEMO_ADMIN_PASSWORD'])


def _create_user(admin: dict, username: str, password: str, full_name: str, role: str, **extra) -> dict:
    response = client.post(
        '/api/admin/users',
        headers=admin,
        json={'username': username, 'password': password, 'full_name': full_name, 'role': role, **extra},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture()
def contour_world() -> dict:
    admin = _admin()
    users = {
        'req1': _create_user(admin, 'req1', 'pytest-req1-pw', 'Сергеев Иван Сергеевич', 'requester'),
        'req2': _create_user(admin, 'req2', 'pytest-req2-pw', 'Павлова Анна', 'requester'),
        'oper1': _create_user(admin, 'oper1', 'pytest-oper1-pw', 'Хозяйственная служба', 'operator'),
        'oper2': _create_user(admin, 'oper2', 'pytest-oper2-pw', 'Электрослужба', 'operator'),
        'oper3': _create_user(admin, 'oper3', 'pytest-oper3-pw', 'Сантехслужба', 'operator'),
    }
    return {'admin': admin, 'users': users}


def _ticket_payload(service_operator_id: int | None, title: str = 'Протекает кран в кабинете 301') -> dict:
    payload = {
        'title': title,
        'description': 'С утра в кабинете 301 протекает кран, вода на полу, нужен мастер.',
        'reporter': 'Сергеев Иван Сергеевич',
        'department': 'Бухгалтерия',
        'impacted_users': 1,
    }
    if service_operator_id is not None:
        payload['service_operator_id'] = service_operator_id
    return payload


def test_total_operator_flag_migrated_for_operator_login() -> None:
    headers = _login('operator', os.environ['DEMO_OPERATOR_PASSWORD'])
    me = client.get('/api/auth/me', headers=headers).json()['user']
    assert me['role'] == 'operator'
    assert me['is_total_operator'] is True


def test_migration_is_idempotent_and_preserves_admin_choice(contour_world) -> None:
    from app.db import DB_PATH, init_db

    admin = contour_world['admin']
    users = client.get('/api/admin/users', headers=admin).json()['items']
    total = next(u for u in users if u['username'] == 'operator')
    # администратор снимает флаг — повторный старт приложения не должен вернуть его обратно
    response = client.patch(f"/api/admin/users/{total['id']}", headers=admin, json={'is_total_operator': False})
    assert response.status_code == 200 and response.json()['is_total_operator'] is False
    init_db()
    init_db()
    conn = sqlite3.connect(DB_PATH)
    flag = conn.execute("SELECT is_total_operator FROM users WHERE username = 'operator'").fetchone()[0]
    count_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    conn.close()
    assert flag == 0
    assert count_users == 8


def test_contour_isolation(contour_world) -> None:
    oper1_id = contour_world['users']['oper1']['id']
    req1 = _login('req1', 'pytest-req1-pw')
    created = client.post('/api/tickets', headers=req1, json=_ticket_payload(oper1_id))
    assert created.status_code == 200, created.text
    ticket = created.json()
    tid = ticket['id']
    assert ticket['service_operator_id'] == oper1_id
    assert ticket['service_operator_name'] == 'Хозяйственная служба'

    allowed = {
        'req1': req1,
        'oper1': _login('oper1', 'pytest-oper1-pw'),
        'operator': _login('operator', os.environ['DEMO_OPERATOR_PASSWORD']),
        'admin': contour_world['admin'],
    }
    for name, headers in allowed.items():
        assert client.get(f'/api/tickets/{tid}', headers=headers).status_code == 200, name
        assert tid in [t['id'] for t in client.get('/api/tickets', headers=headers).json()], name

    for name in ('operator', 'admin', 'oper1'):
        queue = client.get('/api/dashboard/queue', headers=allowed[name]).json()
        assert tid in [t['id'] for t in queue['items']], name
        assert client.get('/api/dashboard/stats', headers=allowed[name]).json()['total'] >= 1

    oper2 = _login('oper2', 'pytest-oper2-pw')
    assert client.get(f'/api/tickets/{tid}', headers=oper2).status_code == 404
    assert tid not in [t['id'] for t in client.get('/api/tickets', headers=oper2).json()]
    assert client.get('/api/dashboard/queue', headers=oper2).json()['total'] == 0
    assert client.get('/api/dashboard/stats', headers=oper2).json()['total'] == 0
    for method, path, body in [
        ('post', f'/api/tickets/{tid}/status', {'status': 'in_progress'}),
        ('post', f'/api/tickets/{tid}/comments', {'body': 'чужой контур', 'visibility': 'internal'}),
        ('post', f'/api/tickets/{tid}/analyze', None),
        ('post', f'/api/tickets/{tid}/decision', {'decision': 'reject', 'reason': 'чужой контур'}),
        ('post', f'/api/tickets/{tid}/apply-fields', {'title': 'Чужая правка'}),
        ('get', f'/api/tickets/{tid}/knowledge', None),
        ('get', f'/api/tickets/{tid}/similar', None),
        ('get', f'/api/tickets/{tid}/attachments', None),
    ]:
        response = getattr(client, method)(path, headers=oper2, **({'json': body} if body is not None else {}))
        assert response.status_code in (403, 404), (path, response.status_code)

    export = client.get('/api/export/tickets', headers=oper2).json()
    assert export['counts']['tickets'] == 0
    csv_text = client.get('/api/export/tickets?format=csv', headers=oper2).text
    assert 'Протекает кран' not in csv_text
    assert 'Протекает кран' in client.get('/api/export/tickets?format=csv', headers=allowed['operator']).text

    # владелец контура работает с заявкой как раньше
    oper1 = allowed['oper1']
    assert client.post(f'/api/tickets/{tid}/status', headers=oper1, json={'status': 'in_progress'}).status_code == 200
    comment = client.post(
        f'/api/tickets/{tid}/comments', headers=oper1, json={'body': 'Мастер выехал', 'visibility': 'public'}
    )
    assert comment.status_code == 200

    # другой заявитель заявку не видит
    req2 = _login('req2', 'pytest-req2-pw')
    assert client.get(f'/api/tickets/{tid}', headers=req2).status_code == 404
    assert client.get('/api/tickets', headers=req2).json() == []


def test_legacy_ticket_without_contour_visible_only_to_total_and_admin(contour_world) -> None:
    total = _login('operator', os.environ['DEMO_OPERATOR_PASSWORD'])
    created = client.post('/api/tickets', headers=total, json=_ticket_payload(None, 'Общий пул без контура'))
    assert created.status_code == 200, created.text
    tid = created.json()['id']
    assert created.json()['service_operator_id'] is None
    assert client.get(f'/api/tickets/{tid}', headers=contour_world['admin']).status_code == 200
    assert client.get(f'/api/tickets/{tid}', headers=_login('oper1', 'pytest-oper1-pw')).status_code == 404


def test_requester_bindings_limit_dropdown_and_backend(contour_world) -> None:
    admin = contour_world['admin']
    u = contour_world['users']
    req1 = _login('req1', 'pytest-req1-pw')

    # без привязок — все операторы сервисных служб, без Total operator
    fallback = client.get('/api/service-operators', headers=req1).json()
    names = {op['username'] for op in fallback['items']}
    assert names == {'oper1', 'oper2', 'oper3'}
    assert fallback['bound'] is False and fallback['required'] is True

    # без выбора сервисной поддержки заявка не принимается
    assert client.post('/api/tickets', headers=req1, json=_ticket_payload(None)).status_code == 422

    response = client.put(
        f"/api/admin/users/{u['req1']['id']}/operators",
        headers=admin,
        json={'operator_ids': [u['oper1']['id'], u['oper2']['id']]},
    )
    assert response.status_code == 200, response.text
    assert sorted(response.json()['operator_ids']) == sorted([u['oper1']['id'], u['oper2']['id']])

    dropdown = client.get('/api/service-operators', headers=req1).json()
    assert {op['username'] for op in dropdown['items']} == {'oper1', 'oper2'}
    assert dropdown['bound'] is True

    rejected = client.post('/api/tickets', headers=req1, json=_ticket_payload(u['oper3']['id']))
    assert rejected.status_code == 403
    assert client.post('/api/tickets', headers=req1, json=_ticket_payload(u['oper2']['id'])).status_code == 200

    # Total operator нельзя выбрать как сервисную поддержку
    users = client.get('/api/admin/users', headers=admin).json()['items']
    total_id = next(x['id'] for x in users if x['username'] == 'operator')
    assert client.post('/api/tickets', headers=req1, json=_ticket_payload(total_id)).status_code == 403
    bad = client.put(f"/api/admin/users/{u['req1']['id']}/operators", headers=admin, json={'operator_ids': [total_id]})
    assert bad.status_code == 400
    # привязка возможна только для заявителя
    bad = client.put(f"/api/admin/users/{u['oper1']['id']}/operators", headers=admin, json={'operator_ids': []})
    assert bad.status_code == 400

    # привязки видны в панели администратора; у req2 привязок нет
    users = {x['username']: x for x in client.get('/api/admin/users', headers=admin).json()['items']}
    assert sorted(users['req1']['operator_ids']) == sorted([u['oper1']['id'], u['oper2']['id']])
    assert users['req2']['operator_ids'] == []

    # PATCH с operator_ids тоже обновляет привязки; удаление оператора снимает привязку
    response = client.patch(
        f"/api/admin/users/{u['req1']['id']}", headers=admin, json={'operator_ids': [u['oper2']['id']]}
    )
    assert response.status_code == 200 and response.json()['operator_ids'] == [u['oper2']['id']]
    assert client.delete(f"/api/admin/users/{u['oper2']['id']}", headers=admin).status_code == 200
    after = client.get('/api/service-operators', headers=req1).json()
    assert {op['username'] for op in after['items']} == {'oper1', 'oper3'}  # fallback: привязок не осталось

    # обычный оператор и Total operator в форме тикета
    oper1 = _login('oper1', 'pytest-oper1-pw')
    assert [op['username'] for op in client.get('/api/service-operators', headers=oper1).json()['items']] == ['oper1']
    assert client.post('/api/tickets', headers=oper1, json=_ticket_payload(u['oper3']['id'])).status_code == 403
    own = client.post('/api/tickets', headers=oper1, json=_ticket_payload(None))
    assert own.status_code == 200 and own.json()['service_operator_id'] == u['oper1']['id']


def test_requester_ticket_list_shows_contour_name(contour_world) -> None:
    req1 = _login('req1', 'pytest-req1-pw')
    oper3 = contour_world['users']['oper3']['id']
    client.post('/api/tickets', headers=req1, json=_ticket_payload(oper3))
    items = client.get('/api/tickets', headers=req1).json()
    assert items[0]['service_operator_name'] == 'Сантехслужба'
    assert 'assigned_group' not in items[0]


@pytest.mark.parametrize('field', ['username', 'full_name', 'role', 'created_at'])
@pytest.mark.parametrize('order', ['asc', 'desc'])
def test_admin_user_sorting(contour_world, field: str, order: str) -> None:
    admin = contour_world['admin']
    response = client.get(f'/api/admin/users?sort={field}&order={order}', headers=admin)
    assert response.status_code == 200, response.text
    items = response.json()['items']
    assert len(items) == 8
    labels = {'admin': 'Администратор', 'operator': 'Оператор', 'requester': 'Заявитель'}

    def key(u):
        if field == 'role':
            return labels[u['role']].casefold()
        if field == 'created_at':
            return u['created_at']
        return str(u[field]).casefold().replace('ё', 'е')

    keys = [key(u) for u in items]
    assert keys == sorted(keys, reverse=(order == 'desc'))
    if field == 'role' and order == 'asc':
        assert items[0]['role'] == 'admin' and items[-1]['role'] == 'operator'


def test_admin_user_sorting_rejects_unknown_field(contour_world) -> None:
    assert client.get('/api/admin/users?sort=password', headers=contour_world['admin']).status_code == 422
    assert client.get('/api/admin/users', headers=_login('operator', os.environ['DEMO_OPERATOR_PASSWORD'])).status_code == 403


def test_total_operator_flag_managed_by_admin(contour_world) -> None:
    admin = contour_world['admin']
    oper3 = contour_world['users']['oper3']
    req1 = _login('req1', 'pytest-req1-pw')
    tid = client.post('/api/tickets', headers=req1, json=_ticket_payload(contour_world['users']['oper1']['id'])).json()['id']
    headers = _login('oper3', 'pytest-oper3-pw')
    assert client.get(f'/api/tickets/{tid}', headers=headers).status_code == 404
    response = client.patch(f"/api/admin/users/{oper3['id']}", headers=admin, json={'is_total_operator': True})
    assert response.status_code == 200 and response.json()['is_total_operator'] is True
    assert client.get(f'/api/tickets/{tid}', headers=headers).status_code == 200
    # Total operator исчезает из списка выбора сервисной поддержки
    names = {op['username'] for op in client.get('/api/service-operators', headers=req1).json()['items']}
    assert 'oper3' not in names
