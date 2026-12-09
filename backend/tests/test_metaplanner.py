import os
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def login_as_operator() -> dict:
    response = client.post(
        '/api/auth/login',
        json={'username': 'operator', 'password': os.environ['DEMO_OPERATOR_PASSWORD']},
    )
    assert response.status_code == 200
    return response.json()


def auth_headers(token: str) -> dict:
    return {'Authorization': f'Bearer {token}'}


def test_metaplanner_static_pages_are_served():
    dashboard = client.get('/metaplanner')
    assert dashboard.status_code == 200
    assert 'data-page="dashboard"' in dashboard.text
    assert 'MetaPlanner' in dashboard.text

    designer = client.get('/metaplanner/plan-designer')
    assert designer.status_code == 200
    assert 'data-page="designer"' in designer.text
    assert 'Конструктор' in designer.text

    lab = client.get('/metaplanner/scenario-lab')
    assert lab.status_code == 200
    assert 'data-page="lab"' in lab.text
    assert 'Сценарная лаборатория' in lab.text


def test_metaplanner_config_and_run_flow():
    token = login_as_operator()['token']

    config_response = client.get(
        '/api/metaplanner/config',
        headers=auth_headers(token),
    )
    assert config_response.status_code == 200
    config_payload = config_response.json()
    assert config_payload['config']['slot_labels']
    assert config_payload['config_overview']['resources'] >= 1

    run_response = client.post(
        '/api/metaplanner/run',
        json={'persist': False},
        headers=auth_headers(token),
    )
    assert run_response.status_code == 200
    run_payload = run_response.json()
    assert run_payload['summary']['objective_total'] > 0
    assert run_payload['summary']['sla_viol_rate_pct'] >= 0
    assert run_payload['policy']['slots']
    assert len(run_payload['comparison']['methods']) == 3
    assert run_payload['operations']['stats']['total'] >= 0
    assert run_payload['actions']


def test_metaplanner_latest_payload_is_available():
    token = login_as_operator()['token']
    latest = client.get(
        '/api/metaplanner/latest',
        headers=auth_headers(token),
    )
    assert latest.status_code == 200
    payload = latest.json()
    assert payload['summary']['cost'] >= 0
    assert payload['metadata']['particles'] >= 1
    assert payload['policy']['resource_rows']
    assert payload['comparison']['scenarios']
