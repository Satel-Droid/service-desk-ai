"""Исследовательский контур: API, журнал, экспорт, безопасность (SPEC §10.1 T-11, T-12, T-16)."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import time
import zipfile

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.research_contour import jobs, store

client = TestClient(app)
P = '/api/research-contour'

SMALL = {
    'strategies': ['greedy', 'conservative', 'hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search'],
    'params': {'particles': 5, 'iterations': 5, 'local_search_steps': 2},
    'seeds_mode': 'list', 'seeds': [42, 1],
    'noise_reevals': 3, 'landscape_K': 5,
}


@pytest.fixture(autouse=True)
def rc_dir(tmp_path, monkeypatch):
    monkeypatch.setenv('RC_DATA_DIR', str(tmp_path / 'rc'))
    yield tmp_path / 'rc'
    jobs.MANAGER.shutdown()


def login(user: str) -> dict:
    r = client.post('/api/auth/login', json={'username': user, 'password': os.environ['DEMO_' + user.upper() + '_PASSWORD']})
    assert r.status_code == 200
    return {'Authorization': f"Bearer {r.json()['token']}"}


def wait_done(run_id: str, h: dict, timeout: float = 90) -> dict:
    t0 = time.time()
    while time.time() - t0 < timeout:
        rec = client.get(f'{P}/runs/{run_id}', headers=h).json()
        if rec['status'] in ('done', 'failed', 'cancelled'):
            return rec
        time.sleep(0.3)
    raise AssertionError(f'прогон {run_id} не завершился за {timeout} с')


def test_page_and_roles():
    page = client.get('/research-contour')
    assert page.status_code == 200 and 'Исследовательский контур MetaPlanner' in page.text
    assert client.get(f'{P}/meta').status_code == 401
    assert client.get(f'{P}/meta', headers=login('requester')).status_code == 403
    assert client.post(f'{P}/runs', json={}, headers=login('requester')).status_code == 403
    meta = client.get(f'{P}/meta', headers=login('operator')).json()
    assert meta['yaml_params']['lambda_cvar'] == 0.40 and meta['yaml_params']['particles'] == 20
    assert meta['reference']['table12']['hybrid_bpso']['objective_total'] == 298.67
    assert meta['environment']['numpy'] and meta['environment']['python']
    assert '0,9' in meta['des_note'] and 'упрощённая модель' in meta['des_note']
    wl = client.get(f'{P}/workload?preset=chapter4', headers=login('operator')).json()
    assert len(wl['scenarios']) == 4 and wl['modified'] is False


@pytest.mark.parametrize('body', [
    {'params': {'lambda_cvar': 2.5}},
    {'params': {'risk_alpha': 0.3}},
    {'params': {'particles': 4}},
    {'params': {'iterations': 101}},
    {'params': {'c1': 4.5}},
    {'params': {'local_search_steps': 31}},
    {'seed': -1},
    {'seeds_mode': 'offset', 'repeats': 31},
    {'noise_reevals': 301},
    {'landscape_K': 4},
    {'strategies': ['unknown']},
    {'strategies': []},
    {'workload': {'scale': 2.5}},
    {'workload': {'probabilities': {'normal_day': 1.5}}},
    {'workload': {'enabled': {'normal_day': False, 'peak_day': False, 'complex_spike': False, 'uneven_wave': False}}},
    {'workload': {'enabled': {'no_such': False}}},
    {'seeds_mode': 'list', 'seeds': [1, 1]},
])
def test_validation_422(body):
    r = client.post(f'{P}/runs', json=body, headers=login('operator'))
    assert r.status_code == 422, r.text


def test_budget_guard(monkeypatch):
    monkeypatch.setenv('RC_MAX_EVALS', '1000')
    r = client.post(f'{P}/runs', json={'mode': 'table12'}, headers=login('operator'))
    assert r.status_code == 422 and 'RC_MAX_EVALS' in r.json()['detail']


def test_t11_run_frames_idempotency_and_t12_export(rc_dir):
    h = login('operator')
    r = client.post(f'{P}/runs', json=SMALL, headers=h)
    assert r.status_code == 202, r.text
    body = r.json()
    run_id = body['run_id']
    assert body['status'] == 'queued' and body['est_evals'] > 0
    # идемпотентность по config_hash: тот же запрос не пересчитывается
    again = client.post(f'{P}/runs', json=SMALL, headers=h)
    assert again.status_code == 200 and again.json()['run_id'] == run_id and again.json()['existing'] is True
    rec = wait_done(run_id, h)
    assert rec['status'] == 'done', rec.get('error')
    assert rec['environment']['numpy'] and rec['config_hash'] == body['config_hash']
    assert rec['reproduce'].startswith('cd backend && python -m app.research_contour.cli run ') and '--seeds 42,1' in rec['reproduce']
    assert set(rec['results']) == set(SMALL['strategies'])
    hyb = rec['results']['hybrid_bpso']
    assert hyb['summary']['objective_total']['n'] == 2 and hyb['summary']['gbest']['sd'] is not None
    assert rec['results']['random_search']['per_seed'][0]['evals'] == hyb['per_seed'][0]['evals']
    assert rec['results']['greedy']['noise']['sd'] == 0.0
    assert rec['matches_reference']['applicable'] is False
    assert rec['created_at'].endswith('Z') and '+03:00' in rec['created_at_local']
    fr = client.get(f'{P}/runs/{run_id}/frames?after=-1', headers=h).json()
    assert len(fr['frames']) == 2 * 2 * 6  # 2 стратегии роя × 2 seed × (5 итераций + старт)
    later = client.get(f'{P}/runs/{run_id}/frames?after={fr["frames"][10]["k"]}', headers=h).json()
    assert later['frames'][0]['k'] == fr['frames'][11]['k']
    an = client.get(f'{P}/runs/{run_id}/analysis', headers=h).json()
    assert an['pca']['explained'] and len(an['landscape']['Z']) == 6 and an['rastrigin']['gbest']
    forced = client.post(f'{P}/runs', json={**SMALL, 'force': True}, headers=h)
    assert forced.status_code == 202 and forced.json()['run_id'] != run_id
    wait_done(forced.json()['run_id'], h)
    lst = client.get(f'{P}/runs?strategy=random_search', headers=h).json()
    assert lst['total'] == 2
    assert client.get(f'{P}/runs?status=failed', headers=h).json()['total'] == 0

    # T-12: экспорт JSON / CSV (BOM, «;») / ZIP с manifest
    j = client.get(f'{P}/runs/{run_id}/export?format=json', headers=h)
    assert j.status_code == 200 and json.loads(j.content)['run_id'] == run_id
    for table in ('summary', 'per_seed', 'convergence'):
        c = client.get(f'{P}/runs/{run_id}/export?format=csv&table={table}', headers=h)
        assert c.status_code == 200 and c.content.startswith(b'\xef\xbb\xbf')
        rows = list(csv.reader(io.StringIO(c.content.decode('utf-8-sig')), delimiter=';'))
        assert len(rows) > 1 and '(' in rows[0][0]
    png = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
    z = client.post(f'{P}/runs/{run_id}/export/zip', json={'pngs': {'convergence': png}}, headers=h)
    assert z.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(z.content))
    names = set(zf.namelist())
    assert {'README.txt', 'run.json', 'summary.csv', 'per_seed.csv', 'convergence.csv', 'console.txt',
            'manifest.json', 'fig_convergence.png'} <= names
    assert all(n.isascii() for n in names)
    manifest = json.loads(zf.read('manifest.json'))
    for name, meta in manifest['files'].items():
        assert hashlib.sha256(zf.read(name)).hexdigest() == meta['sha256']
    assert 'python -m app.research_contour.cli run' in manifest['reproduce']
    assert client.get(f'{P}/runs/{run_id}/export?format=zip', headers=h).status_code == 200
    fig = client.get(f'{P}/runs/{run_id}/figure/convergence.png', headers=h)
    assert fig.status_code in (200, 501)
    # срез ландшафта по запросу
    land = client.post(f'{P}/landscape', json={'run_id': run_id, 'K': 5, 'direction_seed': 1}, headers=h)
    assert land.status_code == 200 and len(land.json()['Z']) == 6
    # удаление: только admin
    assert client.delete(f'{P}/runs/{run_id}', headers=h).status_code == 403
    assert client.delete(f'{P}/runs/{run_id}', headers=login('admin')).status_code == 200
    assert client.get(f'{P}/runs/{run_id}', headers=h).status_code == 404


def test_t11_cancel(rc_dir):
    h = login('operator')
    body = {'strategies': ['hybrid_bpso'], 'seeds_mode': 'preset', 'noise_reevals': 0}
    r = client.post(f'{P}/runs', json=body, headers=h)
    run_id = r.json()['run_id']
    t0 = time.time()
    while time.time() - t0 < 30:
        rec = client.get(f'{P}/runs/{run_id}', headers=h).json()
        if rec['status'] == 'running' and rec.get('progress'):
            break
        time.sleep(0.2)
    assert rec['status'] == 'running'
    c = client.post(f'{P}/runs/{run_id}/cancel', headers=h)
    assert c.status_code == 200
    rec = client.get(f'{P}/runs/{run_id}', headers=h).json()
    assert rec['status'] == 'cancelled'
    assert client.post(f'{P}/runs/{run_id}/cancel', headers=h).status_code == 409


def test_timeout_marks_failed(rc_dir, monkeypatch):
    monkeypatch.setenv('RC_JOB_TIMEOUT_S', '1')
    h = login('operator')
    r = client.post(f'{P}/runs', json={'strategies': ['hybrid_bpso'], 'seeds_mode': 'preset', 'noise_reevals': 0}, headers=h)
    rec = wait_done(r.json()['run_id'], h, timeout=30)
    assert rec['status'] == 'failed' and 'таймаут' in rec['error']


def test_t16_security_paths(rc_dir):
    h = login('operator')
    for bad in ('..%2F..%2Fetc', '20260101-000000-abcdeg', '..', 'x' * 40):
        r = client.get(f'{P}/runs/{bad}', headers=h)
        assert r.status_code in (400, 404), bad
    assert client.get(f'{P}/runs/20260101-000000-abcdef', headers=h).status_code == 404
    assert client.get(f'{P}/runs/20260101-000000-abcdef/export?format=json', headers=h).status_code == 404
    assert client.get(f'{P}/runs/20260101-000000-abcdef/figure/..%2Fx.png', headers=h).status_code in (400, 404)
    assert client.post(f'{P}/applied/..%2F..%2Fx/rollback', headers=login('admin')).status_code in (400, 404)
    with pytest.raises(store.StoreError):
        store.run_path('../../etc')


def test_t16_no_secret_reads():
    """Контур не читает .env/access.dat и не обращается к ключам LLM."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / 'app' / 'research_contour'
    import re
    pattern = re.compile(r"""["'][^"'\n]*(?:access\.dat|\.env)["']|LLM_API_KEY|llm_api_key|OPENAI_API_KEY|os\.environ\[""")
    for p in root.glob('*.py'):
        text = p.read_text(encoding='utf-8')
        assert not pattern.search(text), (p.name, pattern.search(text))

def test_d6_eleven_by_six_accepted_at_default_rejected_at_120000(monkeypatch, rc_dir):
    """11 seed × 6 стратегий при дефолтном RC_MAX_EVALS = 300 000 проходит; при 120 000 — 422."""
    from app.research_contour import engine, jobs
    body = {'strategies': ['greedy', 'conservative', 'hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search'],
            'seeds_mode': 'preset'}
    meta = client.get(f'{P}/meta', headers=login('operator')).json()
    assert meta['settings']['max_evals'] == engine.DEFAULT_MAX_EVALS == 300_000
    req = engine.default_request()
    req['strategies'] = body['strategies']
    req['seeds'] = list(engine.PRESET_SEEDS)
    assert engine.bound_evals(req) == 263765
    assert engine.bound_evals(req) <= meta['settings']['max_evals']
    # не запускаем тяжёлый прогон: submit подменяем, проверяем только приём запроса
    monkeypatch.setattr(jobs.MANAGER, 'submit', lambda run_id: None)
    ok = client.post(f'{P}/runs', json=body, headers=login('operator'))
    assert ok.status_code == 202, ok.text
    assert ok.json()['bound_evals'] == 263765
    monkeypatch.setenv('RC_MAX_EVALS', '120000')
    denied = client.post(f'{P}/runs', json={**body, 'force': True}, headers=login('operator'))
    assert denied.status_code == 422 and '263765' in denied.json()['detail'] and 'RC_MAX_EVALS' in denied.json()['detail']
