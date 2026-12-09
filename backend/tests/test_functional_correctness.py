"""Correctness probes for defense rework features (convert, search, sim, corpus)."""
from __future__ import annotations

import os

from fastapi.testclient import TestClient

from app.main import app
from app.simulation.service import run_sweep
from app.research.synthetic_browser import list_synthetic_cases, resolve_media_path


client = TestClient(app)


def _login() -> dict:
    response = client.post(
        '/api/auth/login',
        json={'username': 'operator', 'password': os.environ['DEMO_OPERATOR_PASSWORD']},
    )
    assert response.status_code == 200
    return {'Authorization': f"Bearer {response.json()['token']}"}


def test_convert_then_search_finds_ticket_by_updated_title():
    headers = _login()
    create = client.post(
        '/api/tickets',
        headers=headers,
        json={
            'title': 'TDD uniqueness alpha-7721',
            'description': 'Исходное описание для convert-flow correctness probe.',
            'reporter': 'Probe User',
            'department': 'QA Lab',
            'impacted_users': 2,
        },
    )
    assert create.status_code == 200
    ticket_id = create.json()['id']

    upload = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=headers,
        files={'file': ('printer_scan.png', b'\x89PNG\r\n\x1a\n' + b'\x00' * 64, 'image/png')},
    )
    assert upload.status_code == 200
    attachment_id = upload.json()['id']

    convert = client.post(
        f'/api/tickets/{ticket_id}/attachments/{attachment_id}/convert',
        headers=headers,
    )
    assert convert.status_code == 200
    payload = convert.json()
    assert payload['editable'] is True
    assert payload['fields']['title']
    assert payload['quality_score'] is not None

    new_title = f'TDD-CONVERTED-{ticket_id}-beta'
    applied_department = 'QA Lab'
    apply_resp = client.post(
        f'/api/tickets/{ticket_id}/apply-fields',
        headers=headers,
        json={
            'title': new_title,
            'description': payload['fields'].get('description') or 'Описание после convert не короче десяти.',
            'reporter': payload['fields'].get('reporter') or 'Probe User',
            'department': applied_department,
            'impacted_users': 2,
            'run_analyze': True,
        },
    )
    assert apply_resp.status_code == 200
    ticket = apply_resp.json()['ticket']
    assert ticket['title'] == new_title
    assert ticket.get('department') == applied_department
    assert ticket.get('latest_suggestion') or apply_resp.json().get('analysis')

    found = client.get('/api/tickets', headers=headers, params={'q': new_title})
    assert found.status_code == 200
    assert any(item['id'] == ticket_id for item in found.json())

    by_dept = client.get('/api/tickets', headers=headers, params={'department': 'QA'})
    assert by_dept.status_code == 200
    assert any(item['id'] == ticket_id for item in by_dept.json())


def test_apply_fields_rejects_too_short_description():
    headers = _login()
    create = client.post(
        '/api/tickets',
        headers=headers,
        json={
            'title': 'Short desc gate',
            'description': 'Достаточно длинное исходное описание заявки.',
            'reporter': 'Probe',
            'department': 'QA',
            'impacted_users': 1,
        },
    )
    ticket_id = create.json()['id']
    bad = client.post(
        f'/api/tickets/{ticket_id}/apply-fields',
        headers=headers,
        json={
            'title': 'Short desc gate 2',
            'description': 'short',
            'reporter': 'Probe',
            'department': 'QA',
            'impacted_users': 1,
        },
    )
    assert bad.status_code == 422


def test_simulation_sweep_has_nonzero_sla_sensitivity_and_timeline():
    result = run_sweep({'replications': 4, 'seed': 42, 'defense_grid': True})
    assert result['kind'] == 'sweep'
    assert result['grid_size'] == 16
    assert result['timeline'] and len(result['timeline']) == 8
    assert 'arrivals' in result['timeline'][0]
    assert 'backlog' in result['timeline'][0]

    rank = result['sensitivity_rank']
    assert rank
    assert rank[0]['delta'] > 0
    assert 'level_means' in rank[0]
    assert len(rank[0]['level_means']) >= 2

    sla_values = [cell['metrics']['sla_violation_rate']['mean'] for cell in result['cells']]
    assert max(sla_values) > min(sla_values)
    assert max(sla_values) > 0


def test_synthetic_browser_lists_media_and_blocks_traversal():
    listing = list_synthetic_cases(media_only=True, limit=5, offset=0)
    if not listing.get('available'):
        # Environment without prebuilt artifacts should soft-fail availability only.
        assert listing['total'] == 0
        return

    assert listing['total'] > 0
    assert listing['items']
    media = listing['items'][0]['media_files']
    assert media
    assert media[0].get('url', '').startswith('/api/research/synthetic-live/media/')

    # path traversal / non-media files must not resolve
    assert resolve_media_path('../../backend/access.dat') is None
    assert resolve_media_path('media/../manifest.json') is None
    assert resolve_media_path('../manifest.json') is None

    rel = media[0]['path']
    target = resolve_media_path(rel)
    assert target is not None
    assert target.exists()


def test_synthetic_live_http_media_fetch():
    headers = _login()
    listing = client.get('/api/research/synthetic-live?mediaOnly=true&limit=1', headers=headers)
    assert listing.status_code == 200
    payload = listing.json()
    if not payload.get('available') or not payload.get('items'):
        return
    rel = payload['items'][0]['media_files'][0]['path']
    media = client.get(f'/api/research/synthetic-live/media/{rel}', headers=headers)
    assert media.status_code == 200
    assert len(media.content) > 50


def test_playbooks_differ_for_different_incidents_via_analyze():
    headers = _login()
    cases = [
        {
            'title': 'Не работает VPN на филиале',
            'description': 'Филиал не подключается к VPN, 1С недоступна сотрудникам.',
            'reporter': 'Net User',
            'department': 'Филиал',
            'impacted_users': 15,
        },
        {
            'title': 'Принтер не печатает этикетки',
            'description': 'Очередь печати зависла, этикетки на складе не печатаются.',
            'reporter': 'Warehouse',
            'department': 'Склад',
            'impacted_users': 3,
        },
    ]
    steps = []
    for case in cases:
        created = client.post('/api/tickets', headers=headers, json=case)
        assert created.status_code == 200
        tid = created.json()['id']
        analyzed = client.post(f'/api/tickets/{tid}/analyze', headers=headers)
        assert analyzed.status_code == 200
        suggestion = analyzed.json().get('latest_suggestion') or {}
        steps.append(suggestion.get('next_step') or '')
        assert suggestion.get('next_step')
        assert suggestion.get('explanation')
    assert steps[0] != steps[1]


def test_ready_and_export_functional():
    headers = _login()
    ready = client.get('/ready')
    assert ready.status_code == 200
    assert 'llm' in ready.json()
    assert 'configured' in ready.json()['llm']

    # empty DB still returns CSV header (export is usable for commission)
    export_empty = client.get('/api/export/tickets?format=csv', headers=headers)
    assert export_empty.status_code == 200
    assert b'id' in export_empty.content
    assert b'title' in export_empty.content

    client.post(
        '/api/tickets',
        headers=headers,
        json={
            'title': 'Export row ticket',
            'description': 'Нужна строка в CSV после создания заявки.',
            'reporter': 'Exporter',
            'department': 'QA Lab',
            'impacted_users': 1,
        },
    )
    export = client.get('/api/export/tickets?format=csv', headers=headers)
    assert export.status_code == 200
    assert b'Export row ticket' in export.content
