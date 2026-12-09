"""Исследовательский контур: CLI и скрипты Приложения Ж дают те же числа, что API (T-15), §10.2 (путь 2), T-14."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.research_contour import jobs

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
client = TestClient(app)
P = '/api/research-contour'


def run(args, env=None, cwd=BACKEND):
    e = {**os.environ, **(env or {})}
    # encoding='utf-8': на Windows stdout дочернего процесса иначе декодируется в cp1251/cp866 и ломает (λ=0.40)
    return subprocess.run([sys.executable, *args], cwd=cwd, env=e, capture_output=True, text=True,
                      encoding='utf-8', errors='replace', timeout=180)


@pytest.fixture(scope='module')
def api_table12(tmp_path_factory):
    rc = tmp_path_factory.mktemp('rc')
    old = os.environ.get('RC_DATA_DIR')
    os.environ['RC_DATA_DIR'] = str(rc)
    try:
        from app.db import init_db
        init_db()  # модульная фикстура выполняется раньше autouse reset_db из conftest
        r = client.post('/api/auth/login', json={'username': 'operator', 'password': os.environ['DEMO_OPERATOR_PASSWORD']})
        h = {'Authorization': f"Bearer {r.json()['token']}"}
        run_id = client.post(f'{P}/runs', json={'mode': 'table12'}, headers=h).json()['run_id']
        t0 = time.time()
        while time.time() - t0 < 90:
            rec = client.get(f'{P}/runs/{run_id}', headers=h).json()
            if rec['status'] in ('done', 'failed'):
                break
            time.sleep(0.3)
        assert rec['status'] == 'done', rec.get('error')
        an = client.get(f'{P}/runs/{run_id}/analysis', headers=h).json()
        t12 = client.get(f'{P}/table12?run_id={run_id}', headers=h).json()
        yield rec, an, t12
    finally:
        jobs.MANAGER.shutdown()
        if old is None:
            os.environ.pop('RC_DATA_DIR', None)
        else:
            os.environ['RC_DATA_DIR'] = old


def test_api_reference_badge(api_table12):
    rec, _, t12 = api_table12
    assert rec['matches_reference'] == {'table12': True, 'deviations': [], 'applicable': True}
    assert rec['is_reference'] is True
    rows = {r['strategy']: r for r in t12['rows']}
    assert rows['hybrid_bpso']['objective_total'] == 298.67
    assert abs(rows['hybrid_bpso']['exact']['objective_total'] - 298.6733962052218) <= 1e-9


def test_cli_verify_exit0():
    r = run(['-m', 'app.research_contour.cli', 'verify'])
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith('OK  F_total=298.67  greedy=470.37  conservative=2096.19  (λ=0.40)')
    assert 'numpy' in r.stdout and 'python' in r.stdout


def test_t15_cli_table12_matches_api(api_table12, tmp_path):
    rec, an, t12 = api_table12
    out = tmp_path / 't12.json'
    r = run(['-m', 'app.research_contour.cli', 'table12', '--json', str(out)])
    assert r.returncode == 0, r.stderr
    cli = json.loads(out.read_text(encoding='utf-8'))
    assert [row['exact'] for row in cli['rows']] == [row['exact'] for row in t12['rows']]
    api_hist = an['history']['hybrid_bpso']
    assert [h['gbest'] for h in cli['history']] == [h['gbest'] for h in api_hist]


def test_t15_experiment_wrappers_match_api(api_table12, tmp_path):
    rec, an, _ = api_table12
    env = {'RC_DATA_DIR': str(tmp_path)}
    r = run(['experiment/bpso_trace.py', '--seeds', '42'], env)
    assert r.returncode == 0, r.stderr
    outd = tmp_path / 'experiment_out'
    tr = json.loads((outd / 'bpso_trace.json').read_text(encoding='utf-8'))
    hyb = rec['results']['hybrid_bpso']['per_seed'][0]
    assert tr['reference_objective_total'] == hyb['metrics']['objective_total']
    assert tr['gbest'] == hyb['gbest'] and tr['evals'] == hyb['evals']
    assert [h['hamming_pair'] for h in tr['history']] == [h['D_H'] for h in an['history']['hybrid_bpso']]
    r = run(['experiment/noise_check.py'], env)
    nz = json.loads((outd / 'noise_check.json').read_text())
    api_nz = rec['results']['hybrid_bpso']['noise']
    assert nz['mean'] == api_nz['mean'] and nz['std'] == api_nz['sd'] and nz['max'] == api_nz['max']
    r = run(['experiment/landscape_slice.py'], env)
    ls = json.loads((outd / 'landscape_slice.json').read_text())
    assert ls['z00'] == an['landscape']['z00'] and ls['argmin'] == an['landscape']['argmin']
    r = run(['experiment/pso_test.py'], env)
    ps = json.loads((outd / 'pso_rastrigin.json').read_text())
    assert ps['gbest'] == an['rastrigin']['gbest']


def test_engine_import_does_not_touch_app_config():
    """CLI verify не импортирует app.config (тот читает backend/.env) — контур работает при пустом .env."""
    code = 'import sys, app.research_contour.engine, app.research_contour.cli; print("app.config" in sys.modules)'
    r = run(['-c', code])
    assert r.stdout.strip() == 'False', r.stdout + r.stderr


@pytest.mark.skipif(shutil.which('git') is None or not (REPO / '.git').exists(), reason='нет git-репозитория')
@pytest.mark.skipif(not (REPO / 'tools' / 'check_additive.py').exists(), reason='tools/check_additive.py не входит в публичный репозиторий')
def test_t14_check_additive():
    r = run([str(REPO / 'tools' / 'check_additive.py')], cwd=REPO)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'OK' in r.stdout
