from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_serves_splash_with_signin_to_portal():
    resp = client.get('/')
    assert resp.status_code == 200
    assert 'Service Request Log' in resp.text
    assert 'href="/portal"' in resp.text and 'Sign in' in resp.text
    assert client.get('/assets/splash/service-request-log.jpg').status_code == 200
    assert client.get('/assets/splash/service-request-log.webp').status_code == 200


def test_portal_heading_has_no_trailing_period():
    resp = client.get('/portal')
    assert resp.status_code == 200
    assert 'техническим процессам)</h1>' in resp.text
    assert 'техническим процессам).</h1>' not in resp.text


def test_portal_links_to_simulation_experiment_page():
    portal = client.get('/portal')
    assert 'href="/research-contour"' in portal.text
    page = client.get('/research-contour')
    assert page.status_code == 200
    assert 'Исследовательский контур' in page.text or 'research' in page.text.lower()
    # API закрыт для неавторизованных (только operator/admin)
    assert client.get('/api/research-contour/meta').status_code == 401
