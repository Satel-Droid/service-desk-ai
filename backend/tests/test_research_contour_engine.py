"""Исследовательский контур: ядро расчёта (SPEC §10.1 T-01…T-09, R-1, R-2)."""
from __future__ import annotations

import copy
import multiprocessing as mp
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pytest

from app.metaplanner.optimize import optimize
from app.research_contour import engine

ROOT = Path(__file__).resolve().parents[1]
SEEDS11 = [42] + list(range(1, 11))


def _r2(x):
    return round(float(x), 2)


def _job(args):
    """Один seed: трассируемый BPSO (+ при необходимости optimize() для parity)."""
    kind, seed, overrides, with_optimize = args
    cfg_dict = engine.default_config_dict()
    for key, value in overrides.items():
        if key in ('particles', 'iterations', 'local_search_steps'):
            cfg_dict['bpso'][key] = value
        else:
            cfg_dict[key] = value
    cfg = engine.make_cfg(cfg_dict, seed=seed, local_search_steps=0 if kind == 'pure' else None)
    tr = engine.traced_bpso(cfg)
    out = {'kind': kind, 'seed': seed, 'overrides': overrides, 'gbest': tr['gbest'],
           'reported': tr['metrics']['objective_total'], 'vector': tr['best_vector'], 'evals': tr['evals']}
    if with_optimize:
        ref = optimize(engine.make_cfg(cfg_dict, seed=seed, local_search_steps=0 if kind == 'pure' else None))
        out['opt_vector'] = ref.best_vector
        out['opt_total'] = ref.best_metrics.objective_total
    return out


@pytest.fixture(scope='module')
def swarm_runs():
    """11 seed гибрида + parity-конфигурации; независимые seed считаются параллельно (у каждого свой rng)."""
    jobs = [('hybrid', s, {}, s in (42, 1, 2, 3)) for s in SEEDS11]
    jobs += [('hybrid', 42, {'lambda_cvar': 0.2}, True), ('hybrid', 42, {'particles': 8, 'iterations': 10}, True),
             ('pure', 42, {}, True)]
    with ProcessPoolExecutor(max_workers=4, mp_context=mp.get_context('spawn')) as ex:
        results = list(ex.map(_job, jobs))
    return results


def _eq_job(args):
    seed, budget = args
    res = engine.run_strategy(engine.default_config_dict(), 'bpso_pure_eq', seed, budget=budget)
    return {'seed': seed, 'gbest': res['gbest'], 'reported': res['metrics']['objective_total'], 'evals': res['evals']}


@pytest.fixture(scope='module')
def equal_budget_runs(swarm_runs):
    """BPSO без ЛП с бюджетом гибрида на том же seed (округление вверх): 11 seed параллельно."""
    hyb = [r for r in swarm_runs if r['kind'] == 'hybrid' and not r['overrides']]
    with ProcessPoolExecutor(max_workers=4, mp_context=mp.get_context('spawn')) as ex:
        eq = list(ex.map(_eq_job, [(r['seed'], r['evals']) for r in hyb]))
    return hyb, eq


@pytest.fixture(scope='module')
def seed42():
    cfg = engine.make_cfg(engine.default_config_dict(), seed=42)
    return engine.traced_bpso(cfg, keep_positions=True)


def test_t01_golden_298_67(seed42):
    m = seed42['metrics']
    assert abs(m['objective_total'] - 298.6733962052218) <= 1e-9
    assert abs(m['objective_mean'] - 204.8565) < 1e-4
    assert abs(m['objective_cvar'] - 234.5423) < 1e-4


def test_control_298_67_and_numpy_pin():
    """Контрольный тест решения приёмки №4: numpy закреплён в requirements, 298,67 на этой версии."""
    req = (ROOT / 'requirements.txt').read_text(encoding='utf-8')
    pins = re.findall(r'^numpy==([0-9.]+)\s*$', req, flags=re.M)
    assert pins == [engine.TESTED_NUMPY], 'numpy должен быть закреплён ровно одной строкой numpy==X'
    res = engine.table12()
    assert abs(res['raw']['hybrid_bpso']['objective_total'] - engine.REFERENCE['golden_objective_total']) <= 1e-9
    if np.__version__ != pins[0]:
        pytest.fail(f'установлен numpy {np.__version__}, а в requirements закреплён {pins[0]} — 298,67 не гарантировано')


def test_t02_parity_with_optimize(swarm_runs):
    checked = 0
    for r in swarm_runs:
        if 'opt_vector' not in r:
            continue
        assert r['vector'] == r['opt_vector'], (r['seed'], r['overrides'])
        assert abs(r['reported'] - r['opt_total']) <= 1e-9, (r['seed'], r['overrides'])
        checked += 1
    assert checked == 7  # seed 42,1,2,3 + λ=0,2 + P=8/iters=10 + без ЛП


def test_t02_optimize_source_unchanged():
    """R-2: реплика сверена с конкретной версией optimize.py."""
    assert engine.optimize_sha256() == engine.OPTIMIZE_SHA256


def test_t03_table12():
    res = engine.table12()
    rows = {r['strategy']: r for r in res['rows']}
    exp = {
        'greedy': (470.37, 0.03, 0.75, 328.68, 0.00),
        'conservative': (2096.19, 0.21, 37.58, 224.00, 72.84),
        'hybrid_bpso': (298.67, 0.26, 4.87, 181.10, 0.00),
    }
    for s, (f, wait, backlog, cost, sla) in exp.items():
        r = rows[s]
        assert (r['objective_total'], r['avg_wait'], r['backlog'], r['cost'], r['sla_viol_rate_pct']) == (f, wait, backlog, cost, sla)
    assert [r['strategy'] for r in res['rows']] == ['greedy', 'conservative', 'hybrid_bpso']
    assert engine.compare_reference(res['raw'])['table12'] is True


def test_sla_rate_matches_metaplanner_service():
    """SLA % и прочие метрики считаются так же, как в MetaPlanner Console."""
    from app import metaplanner_service as ms
    cfg = engine.make_cfg(engine.default_config_dict())
    for strategy in ('greedy', 'conservative'):
        res = engine.baseline(cfg, strategy)
        codec_vec = np.asarray(res['best_vector'], dtype=np.int8)
        payload = ms._evaluate_baseline(cfg, strategy, codec_vec)
        assert abs(payload['summary']['sla_viol_rate_pct'] - round(res['metrics']['sla_viol_rate_pct'], 2)) < 1e-9
        assert abs(payload['summary']['objective_total'] - res['metrics']['objective_total']) < 1e-9


def test_t04_trace_seed42(seed42):
    t = seed42
    assert _r2(t['gbest']) == 286.60
    assert _r2(t['initial_gbest']) == 367.15
    assert t['init_best_index'] == 13  # частица № 14 (нумерация с 1), не жадный план
    assert t['evals'] == 1330
    assert t['last_improvement_iter'] == 25
    assert t['improvements'] == 7
    assert t['stagnation_first_iter'] == 35
    h0, hT = t['history'][0], t['history'][-1]
    assert (round(h0['D_H'], 3), round(hT['D_H'], 3)) == (0.496, 0.447)
    assert (round(h0['D_g'], 3), round(hT['D_g'], 3)) == (0.469, 0.344)
    assert (round(h0['H'], 3), round(hT['H'], 3)) == (0.958, 0.885)
    assert (round(h0['vabs'], 3), round(hT['vabs'], 3)) == (0.397, 1.120)
    sc = {k: _r2(v) for k, v in t['metrics']['scenarios'].items()}
    assert sc == {'normal_day': 196.28, 'peak_day': 234.54, 'complex_spike': 185.41, 'uneven_wave': 204.36}


def test_t05_eleven_seeds(swarm_runs):
    from app.research_contour import stats
    rows = [r for r in swarm_runs if r['kind'] == 'hybrid' and not r['overrides']]
    assert [r['seed'] for r in rows] == SEEDS11
    g = stats.describe([r['gbest'] for r in rows])
    rep = stats.describe([r['reported'] for r in rows])
    assert (_r2(g['mean']), _r2(g['sd']), _r2(g['min']), _r2(g['max'])) == (293.18, 8.49, 283.92, 310.00)
    assert (_r2(rep['mean']), _r2(rep['sd']), _r2(rep['median']), _r2(rep['max'])) == (325.50, 54.98, 301.00, 452.85)


def test_t06_noise_reevals(seed42):
    cfg = engine.make_cfg(engine.default_config_dict())
    nz = engine.noise_reevals(cfg, seed42['best_vector'], 100)
    assert (_r2(nz['mean']), _r2(nz['sd']), _r2(nz['min']), _r2(nz['max'])) == (307.45, 11.01, 286.60, 325.95)


def test_t07_landscape(seed42):
    cfg = engine.make_cfg(engine.default_config_dict())
    land = engine.landscape(cfg, seed42['best_vector'], K=20, direction_seed=0)
    assert _r2(land['z00']) == 315.29
    assert _r2(land['zmin']) == 284.66
    assert land['argmin'] == [0, 14]
    assert _r2(land['zmax']) == 363.85
    assert len(land['Z']) == 21 and len(land['Z'][0]) == 21


def test_t08_pca(seed42):
    p = engine.pca_projection(seed42['_positions'], seed42['_gbest_vectors'], seed42['_current'])
    assert abs(p['explained'][0] * 100 - 2.8) <= 0.05
    assert abs(p['explained'][1] * 100 - 2.0) <= 0.05
    assert np.asarray(p['Y']).shape == (36, 20, 2)


def test_t09_rastrigin():
    r = engine.rastrigin_pso()
    assert f"{r['gbest'][0]:#.3g}" == '25.0'
    assert f"{r['gbest'][-1]:.3g}" == '0.0155'
    assert np.asarray(r['X']).shape == (36, 20, 2)


def test_random_search_uses_hybrid_budget():
    req = engine.default_request()
    req.update(strategies=['hybrid_bpso', 'random_search'], noise_reevals=0, trace=False, rastrigin=False)
    req['params'].update(particles=6, iterations=6, local_search_steps=3)
    res = engine.run_experiment(req)
    h = res['results']['hybrid_bpso']['per_seed'][0]
    r = res['results']['random_search']['per_seed'][0]
    assert r['evals'] == h['evals'] > 6 * 7
    assert res['comparisons'][0]['a'] == 'hybrid_bpso' and res['comparisons'][0]['b'] == 'random_search'


def test_pure_bpso_matches_optimize_without_ls(swarm_runs):
    pure = next(r for r in swarm_runs if r['kind'] == 'pure')
    assert pure['vector'] == pure['opt_vector']
    assert pure['evals'] == 20 * 36  # без ЛП: P·(1+T) вычислений


def test_config_hash_and_reference_setup():
    req = engine.default_request()
    h1 = engine.config_hash(req)
    assert engine.is_reference_setup(req)
    req2 = copy.deepcopy(req)
    req2['workload'] = {'scale': 1.2}
    assert engine.config_hash(req2) != h1
    assert not engine.is_reference_setup(req2)
    req3 = copy.deepcopy(req)
    req3['params']['lambda_cvar'] = 0.3
    assert not engine.is_reference_setup(req3)


def test_workload_modifications():
    from app.research_contour import workload
    base = engine.default_config_dict()
    out = workload.apply_workload(base, {'scale': 2.0, 'enabled': {'uneven_wave': False}, 'probabilities': {'normal_day': 0.5}})
    ids = [s['id'] for s in out['scenarios']]
    assert ids == ['normal_day', 'peak_day', 'complex_spike']
    assert abs(sum(s['probability'] for s in out['scenarios']) - 1.0) < 1e-12
    assert out['scenarios'][0]['arrivals_by_class']['desktop'][0] == int(round(5 * 2.0))
    with pytest.raises(ValueError):
        workload.apply_workload(base, {'enabled': {s['id']: False for s in base['scenarios']}})
    p = workload.preset_payload(base)
    assert p['modified'] is False and len(p['scenarios']) == 4 and len(p['scenarios'][0]['matrix']) == 4


def test_equal_budget_iterations_rounding_up():
    assert engine.equal_budget_iterations(1330, 20) == 66   # ⌈1330/20⌉ − 1: 20·67 = 1340 ≥ 1330
    assert engine.equal_budget_iterations(1220, 20) == 60   # 1220 кратно 20: ровно 20·61 = 1220
    assert engine.equal_budget_iterations(1309, 20) == 65


def test_d1_equal_budget_pair_matches_tim(equal_budget_runs):
    """D1: пара hybrid − BPSO без ЛП с равным бюджетом (вверх по seed), непарный Уэлч, как в приложении."""
    from app.research_contour import stats
    hyb, eq = equal_budget_runs
    for h, e in zip(hyb, eq):
        assert 0 <= e['evals'] - h['evals'] < 20 and e['evals'] % 20 == 0   # не меньше бюджета гибрида, расхождение < P
    assert sum(e['evals'] for e in eq) == 14460                              # сумма по 11 seed (14 400 у гибрида)
    g = stats.welch_diff([r['gbest'] for r in hyb], [r['gbest'] for r in eq])
    f = stats.welch_diff([r['reported'] for r in hyb], [r['reported'] for r in eq])
    assert [round(g['diff'], 2), round(g['ci95'][0], 2), round(g['ci95'][1], 2)] == [-10.50, -17.17, -3.84]
    assert [round(f['diff'], 2), round(f['ci95'][0], 2), round(f['ci95'][1], 2)] == [4.65, -32.96, 42.27]
    sg = stats.describe([r['gbest'] for r in eq])
    sf = stats.describe([r['reported'] for r in eq])
    assert (_r2(sg['mean']), _r2(sg['sd'])) == (303.68, 6.22) and (_r2(sf['mean']), _r2(sf['sd'])) == (320.85, 14.85)


def test_run_experiment_default_pair_is_equal_budget():
    req = engine.default_request()
    assert 'bpso_pure_eq' in req['strategies'] and 'bpso_pure' not in req['strategies']
    req.update(strategies=['hybrid_bpso', 'bpso_pure_eq', 'bpso_pure'], seeds=[42, 1], noise_reevals=0, trace=False, rastrigin=False)
    req['params'].update(particles=6, iterations=6, local_search_steps=3)
    res = engine.run_experiment(req)
    comps = [c for c in res['comparisons'] if c['b'].startswith('bpso_pure')]
    assert [(c['b'], c['metric'], c['budget'], c['primary']) for c in comps] == [
        ('bpso_pure_eq', 'gbest', 'equal', True), ('bpso_pure_eq', 'objective_total', 'equal', True),
        ('bpso_pure', 'gbest', 'unequal', False), ('bpso_pure', 'objective_total', 'unequal', False)]
    for h, e in zip(res['results']['hybrid_bpso']['per_seed'], res['results']['bpso_pure_eq']['per_seed']):
        assert 0 <= e['evals'] - h['evals'] < 6 and e['budget_hybrid_evals'] == h['evals']
    assert all(r['evals'] == 6 * 7 for r in res['results']['bpso_pure']['per_seed'])


# D6: строгая граница P·(1+T·(1+ls)) не меньше реального числа вычислений (замечание рецензента).
# Цифры рецензента (реально / старая оценка 0,1): P20 T5 — 490/220; P20 T3 — 400/140; P10 T10 ls30 — 680/410;
# P40 T10 — 1300/840; P20 T35 — 1420/1420. На seed 42 (дефолт) совпали 490 и 1300; остальные не совпали
# (370, 560, 1330) — не подгоняем. 400 = seed 2; 1420 = seed 4 (максимум по 11 preset); 680 — несколько
# seed (4, 9, 10), но не 42 и не максимум (800 на seed 5 и 7). Подробности — PERF.md.

D6_CASES = [
    # name, P, T, ls, tim_actual, tim_old_est, seed42_actual
    ('P20 T5', 20, 5, 10, 490, 220, 490),
    ('P20 T3', 20, 3, 10, 400, 140, 370),
    ('P10 T10 ls30', 10, 10, 30, 680, 410, 560),
    ('P40 T10', 40, 10, 10, 1300, 840, 1300),
    ('P20 T35', 20, 35, 10, 1420, 1420, 1330),
]


def _hybrid_cfg(P, T, ls, seed):
    cfg_dict = engine.default_config_dict()
    cfg_dict['bpso'].update(particles=P, iterations=T, local_search_steps=ls)
    return engine.make_cfg(cfg_dict, seed=seed)


def test_d6_bound_not_below_actual_on_tim_sets():
    """Граница ≥ реальных вычислений гибрида; расхождения с цифрами рецензента фиксируются, не подгоняются."""
    mismatches = []
    for name, P, T, ls, tim_actual, tim_old_est, seed42 in D6_CASES:
        ev = engine.traced_bpso(_hybrid_cfg(P, T, ls, 42))['evals']
        bound = engine.hybrid_eval_bound(P, T, ls)
        old_est = P * (1 + T * (1 + ls * 0.1))
        assert ev == seed42, f'{name}: seed 42 дал {ev}, ожидалось зафиксированное {seed42}'
        assert bound >= ev, f'{name}: граница {bound} < реально {ev}'
        assert old_est == tim_old_est
        if ev != tim_actual:
            mismatches.append((name, ev, tim_actual))
        # bpso_pure_eq: бюджет от гибрида, ls=0, вычислений P·(1+T_eq) ≤ границы гибрида
        t_eq = engine.equal_budget_iterations(ev, P)
        eq_dict = engine.default_config_dict()
        eq_dict['bpso'].update(particles=P, iterations=t_eq, local_search_steps=0)
        eq = engine.traced_bpso(engine.make_cfg(eq_dict, seed=42, local_search_steps=0, iterations=t_eq))['evals']
        assert eq == P * (1 + t_eq) and 0 <= eq - ev < P and bound >= eq
    # два совпадения с рецензентом (P20 T5, P40 T10) и три расхождения — как зафиксировано выше
    assert [m[0] for m in mismatches] == ['P20 T3', 'P10 T10 ls30', 'P20 T35']


def test_d6_bound_evals_all_strategies_and_default_limit():
    """11 seed × 6 стратегий: граница 263 765 ≤ дефолтного RC_MAX_EVALS = 300 000 и > прежнего 120 000."""
    req = engine.default_request()
    req['strategies'] = ['greedy', 'conservative', 'hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search']
    req['seeds'] = list(engine.PRESET_SEEDS)
    assert engine.bound_evals(req) == 263765
    assert engine.estimate_evals(req) == 55865   # оценка 0,1 (для времени)
    assert 120_000 < engine.bound_evals(req) <= engine.DEFAULT_MAX_EVALS == 300_000
    # дефолтный набор (табл. 13 + bpso_pure_eq) на 11 seed тоже проходит при 300 000
    req['strategies'] = list(engine.DEFAULT_STRATEGIES)
    assert engine.bound_evals(req) == 170725 and engine.bound_evals(req) <= engine.DEFAULT_MAX_EVALS
    # таблица 13 (один seed) и 11 seed одного гибрида — проходят
    t12 = engine.default_request()
    t12['strategies'] = list(engine.TABLE12_STRATEGIES)
    assert engine.bound_evals(t12) == 8465
    t12['seeds'] = list(engine.PRESET_SEEDS)
    t12['strategies'] = ['hybrid_bpso']
    t12['noise_reevals'] = 0
    assert engine.bound_evals(t12) == 85361
