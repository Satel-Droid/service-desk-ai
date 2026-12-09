"""Исследовательский контур: применение плана и откат (SPEC §8, §10.1 T-13)."""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from app import metaplanner_service
from app.main import app
from app.research_contour import jobs

client = TestClient(app)
P = '/api/research-contour'
SMALL = {'strategies': ['greedy', 'hybrid_bpso'], 'params': {'particles': 5, 'iterations': 5, 'local_search_steps': 1},
         'seeds_mode': 'list', 'seeds': [7], 'noise_reevals': 0, 'landscape_K': 5, 'trace': False}


@pytest.fixture(autouse=True)
def dirs(tmp_path, monkeypatch):
    monkeypatch.setenv('RC_DATA_DIR', str(tmp_path / 'rc'))
    art = tmp_path / 'metaplanner_artifacts'
    monkeypatch.setattr(metaplanner_service, '_artifacts_dir', lambda: art)
    yield art
    jobs.MANAGER.shutdown()


def login(user: str) -> dict:
    r = client.post('/api/auth/login', json={'username': user, 'password': os.environ['DEMO_' + user.upper() + '_PASSWORD']})
    return {'Authorization': f"Bearer {r.json()['token']}"}


def snapshot(d: Path) -> dict[str, str]:
    if not d.exists():
        return {}
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.iterdir()) if p.is_file()}


def make_run(h: dict, body: dict = SMALL) -> str:
    r = client.post(f'{P}/runs', json=body, headers=h)
    run_id = r.json()['run_id']
    t0 = time.time()
    while time.time() - t0 < 60:
        rec = client.get(f'{P}/runs/{run_id}', headers=h).json()
        if rec['status'] in ('done', 'failed', 'cancelled'):
            assert rec['status'] == 'done', rec.get('error')
            return run_id
        time.sleep(0.3)
    raise AssertionError('timeout')


def test_t13_apply_and_bytewise_rollback(dirs):
    admin = login('admin')
    op = login('operator')
    # действующий план студента: обычный прогон MetaPlanner (persist=True) — как «рабочий контур»
    metaplanner_service.run_metaplanner(persist=True)
    before = snapshot(dirs)
    before_bytes = {n: (dirs / n).read_bytes() for n in before}
    assert 'latest_payload.json' in before and 'config_used.yaml' in before

    run_id = make_run(op)
    # только admin
    assert client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'hybrid_bpso'}, headers=op).status_code == 403
    assert client.get(f'{P}/applied', headers=op).status_code == 403
    prev = client.get(f'{P}/runs/{run_id}/apply-preview?strategy=hybrid_bpso', headers=admin)
    assert prev.status_code == 200 and prev.json()['compatibility']['compatible'] is True
    r = client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'hybrid_bpso'}, headers=admin)
    assert r.status_code == 200, r.text
    applied = r.json()
    assert applied['applied_id'] and applied['backup_id'] and applied['source'] == f'research_contour:{run_id}'

    latest_file = metaplanner_service.load_latest_payload()
    assert latest_file['source'] == f'research_contour:{run_id}'
    latest_api = client.get('/api/metaplanner/latest', headers=op).json()
    # get_latest_or_run() перезаписывает поле source значением 'latest' (код студента не меняем),
    # поэтому источник дополнительно передаётся в metadata и в шапке readable_plan
    assert latest_api['metadata']['source'] == f'research_contour:{run_id}'
    assert latest_api['readable_plan'].startswith('> Источник плана: research_contour:')
    vectors = client.get(f'{P}/runs/{run_id}', headers=op).json()
    assert vectors['applied'][0]['backup_id'] == applied['backup_id']
    assert snapshot(dirs) != before

    hist = client.get(f'{P}/applied', headers=admin).json()['items']
    assert hist[0]['applied_id'] == applied['applied_id'] and hist[0]['rolled_back'] is False
    # прогон, на который ссылается применение, удалить нельзя
    assert client.delete(f'{P}/runs/{run_id}', headers=admin).status_code == 409

    rb = client.post(f"{P}/applied/{applied['backup_id']}/rollback", headers=admin)
    assert rb.status_code == 200, rb.text
    assert snapshot(dirs) == before
    for name, data in before_bytes.items():
        assert (dirs / name).read_bytes() == data
    assert client.post(f"{P}/applied/{applied['backup_id']}/rollback", headers=admin).status_code == 409
    hist = client.get(f'{P}/applied', headers=admin).json()['items']
    assert hist[0]['rolled_back'] is True
    # журнал применений — только дописывается
    from app.research_contour import apply as rc_apply
    events = rc_apply.history()
    assert [e['event'] for e in events] == ['apply', 'rollback']


def test_t13_empty_working_contour_rollback_removes_files(dirs):
    admin = login('admin')
    run_id = make_run(admin)
    assert not dirs.exists()
    r = client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'greedy'}, headers=admin)
    assert r.status_code == 200
    assert (dirs / 'latest_payload.json').exists()
    client.post(f"{P}/applied/{r.json()['backup_id']}/rollback", headers=admin)
    assert snapshot(dirs) == {}


def test_t13_incompatible_structure_422(dirs):
    admin = login('admin')
    run_id = make_run(admin)
    cfg = metaplanner_service.default_config_dict()
    cfg['slot_labels'] = cfg['slot_labels'][:6]
    dirs.mkdir(parents=True)
    (dirs / 'config_used.yaml').write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding='utf-8')
    r = client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'hybrid_bpso'}, headers=admin)
    assert r.status_code == 422 and 'несовместим' in r.json()['detail']
    assert snapshot(dirs) == {'config_used.yaml': hashlib.sha256((dirs / 'config_used.yaml').read_bytes()).hexdigest()}


def test_t13_apply_requires_done_and_known_strategy(dirs):
    admin = login('admin')
    run_id = make_run(admin)
    assert client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'bpso_pure'}, headers=admin).status_code == 422
    assert client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'nope'}, headers=admin).status_code == 422
    assert client.post(f'{P}/runs/{run_id}/apply', json={'strategy': 'hybrid_bpso', 'seed': 99}, headers=admin).status_code == 422
    assert client.post(f'{P}/applied/bk-20260101-000000-abcdef/rollback', headers=admin).status_code == 404


def test_d2_apply_preview_shows_noise_spread(dirs):
    """D2: диалог применения показывает разброс повторных оценок плана; 298,67 — одна реализация шума."""
    admin = login('admin')
    run_id = make_run(admin, {'mode': 'table12', 'noise_reevals': 0})
    pv = client.get(f'{P}/runs/{run_id}/apply-preview?strategy=hybrid_bpso&seed=42&noise_n=100', headers=admin).json()
    nz = pv['noise']
    assert nz['n'] == 100
    assert (round(nz['mean'], 2), round(nz['sd'], 2), round(nz['min'], 2), round(nz['max'], 2)) == (307.45, 11.01, 286.60, 325.95)
    assert round(pv['objective_total_reported'], 2) == 298.67 and round(pv['objective_total_single_eval'], 2) == 315.29
    assert client.get(f'{P}/runs/{run_id}/apply-preview?strategy=hybrid_bpso&noise_n=0', headers=admin).json()['noise'] is None
    js = (Path(__file__).resolve().parents[1] / 'app' / 'static' / 'research_contour' / 'assets' / 'app.js').read_text(encoding='utf-8')
    assert 'одна реализация' in js and 'Разброс повторных оценок' in js
