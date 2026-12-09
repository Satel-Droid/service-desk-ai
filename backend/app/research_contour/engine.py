"""Ядро исследовательского контура MetaPlanner — один модуль расчёта для API, UI-воркера и CLI.

Трассируемый BPSO (``traced_bpso``) — новая реализация, **построчно повторяющая**
``app/metaplanner/optimize.py::optimize()`` (тот же порядок обращений к одному
генератору ``np.random.default_rng(seed)``), с дополнительной записью кадров по
итерациям. Дублирование вынужденное: у ``optimize()`` нет хуков, а менять его нельзя.
Совпадение проверяется parity-тестом T-02 (tests/test_research_contour_engine.py).

Исходный файл реплики (R-2 SPEC): app/metaplanner/optimize.py из коммита студента
c22524c, sha256 = OPTIMIZE_SHA256 ниже. Если файл изменится, тест упадёт и реплику
нужно пересмотреть.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import platform
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

import numpy as np
import yaml

from app.metaplanner.baselines import build_conservative_vector, build_greedy_vector
from app.metaplanner.config import load_config_data
from app.metaplanner.encoding import PlanCodec
from app.metaplanner.evaluate import evaluate_vector
from app.metaplanner.models import PlannerConfig
from app.metaplanner.optimize import local_search, sigmoid

from . import RC_VERSION
from . import stats as rc_stats
from . import workload as rc_workload

METAPLANNER_DIR = Path(__file__).resolve().parents[1] / 'metaplanner'
DEFAULT_CONFIG_PATH = METAPLANNER_DIR / 'default_config.yaml'
OPTIMIZE_PATH = METAPLANNER_DIR / 'optimize.py'
OPTIMIZE_SHA256 = '8612133446dcb388269f9f818c527a6dfb9acee36d619cb8785532d81c266a46'
SOURCE_COMMIT = 'c22524c'
# Версия numpy, на которой получены эталонные числа §11 (Python 3.13.5, box, 28.11.2026).
TESTED_NUMPY = '2.5.5'
TESTED_PYTHON = '3.13.5'
SEC_PER_EVAL = 0.0025  # калибровка по замерам box (PERF.md): оценка 2165 вычислений F ↔ 5,5 с (табл. 13), 40 145 ↔ 101,6 с (11 seed × 5 стратегий); LS-множитель оценки 0,1
DEFAULT_MAX_EVALS = 300_000  # лимит RC_MAX_EVALS по умолчанию (полный набор 11 seed × 6 стратегий, граница 263 765, проходит без ручной настройки); переопределяется env

# ---------------------------------------------------------------- справочники

STRATEGIES: dict[str, dict[str, Any]] = {
    'greedy': {'label': 'Жадная', 'table12': True, 'extra': False},
    'conservative': {'label': 'Консервативная', 'table12': True, 'extra': False},
    'hybrid_bpso': {'label': 'Гибридная BPSO (BPSO + локальный поиск)', 'short': 'Гибридная BPSO', 'table12': True, 'extra': False},
    'bpso_pure': {'label': 'BPSO без ЛП, P·(1+T) вычислений (бюджет НЕ равен гибриду)', 'short': 'BPSO без ЛП (P·(1+T))', 'table12': False, 'extra': True},
    'bpso_pure_eq': {'label': 'BPSO без ЛП, равный бюджет (итераций столько, чтобы вычислений F было не меньше, чем у гибрида на том же seed)',
                     'short': 'BPSO без ЛП (= бюджет)', 'table12': False, 'extra': True},
    'random_search': {'label': 'Случайный поиск (тот же бюджет вычислений)', 'short': 'Случайный поиск', 'table12': False, 'extra': True},
}
STRATEGY_ORDER = ['greedy', 'conservative', 'hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search']
EXEC_ORDER = ['hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search', 'greedy', 'conservative']
SWARM_STRATEGIES = {'hybrid_bpso', 'bpso_pure'}          # стратегии с покадровой трассой (графики сходимости, PCA)
BPSO_RESULT_STRATEGIES = SWARM_STRATEGIES | {'bpso_pure_eq'}  # у этих в результате есть gbest и поля роя
BUDGET_FROM_HYBRID = {'bpso_pure_eq', 'random_search'}   # бюджет берётся по числу вычислений F гибрида на том же seed
TABLE12_STRATEGIES = ['greedy', 'conservative', 'hybrid_bpso']
# Набор по умолчанию для произвольного прогона: строки табл. 13 + равнобюджетный BPSO без ЛП (пара «гибрид − BPSO» по умолчанию)
DEFAULT_STRATEGIES = TABLE12_STRATEGIES + ['bpso_pure_eq']
PRESET_SEEDS = [42] + list(range(1, 11))

LIMITS: dict[str, tuple[float, float]] = {
    'lambda_cvar': (0.0, 2.0),
    'risk_alpha': (0.5, 0.99),
    'particles': (5, 60),
    'iterations': (5, 100),
    'inertia': (0.0, 2.0),
    'c1': (0.0, 4.0),
    'c2': (0.0, 4.0),
    'local_search_steps': (0, 30),
    'seed': (0, 10_000_000),
    'repeats': (1, 30),
    'noise_reevals': (0, 300),
    'landscape_K': (5, 30),
    'scale': (0.5, 2.0),
}

# Эталонные числа §11 SPEC (реальные прогоны 28.11.2026).
REFERENCE: dict[str, Any] = {
    'table12': {
        'greedy': {'objective_total': 470.37, 'avg_wait': 0.03, 'backlog': 0.75, 'cost': 328.68, 'sla_viol_rate_pct': 0.00},
        'conservative': {'objective_total': 2096.19, 'avg_wait': 0.21, 'backlog': 37.58, 'cost': 224.00, 'sla_viol_rate_pct': 72.84},
        'hybrid_bpso': {'objective_total': 298.67, 'avg_wait': 0.26, 'backlog': 4.87, 'cost': 181.10, 'sla_viol_rate_pct': 0.00,
                        'objective_mean': 204.86, 'objective_cvar': 234.54},
    },
    'golden_objective_total': 298.6733962052218,
    'seed42': {'gbest': 286.60, 'initial_gbest': 367.15, 'evals': 1330, 'last_improvement_iter': 25, 'improvements': 7,
               'stagnation_first_iter': 35},
    'diversity': {'D_H': [0.496, 0.447], 'D_g': [0.469, 0.344], 'H': [0.958, 0.885], 'vabs': [0.397, 1.120]},
    'multi_seed': {'gbest_mean': 293.18, 'gbest_sd': 8.49, 'gbest_min': 283.92, 'gbest_max': 310.00,
                   'reported_mean': 325.50, 'reported_sd': 54.98, 'reported_median': 301.00, 'reported_max': 452.85},
    'noise': {'mean': 307.45, 'sd': 11.01, 'min': 286.60, 'max': 325.95},
    'landscape': {'z00': 315.29, 'min': 284.66, 'argmin': [0, 14], 'max': 363.85},
    'pca': [2.8, 2.0],
    'rastrigin': {'gbest_first': 25.0, 'gbest_last': 0.0155},
    'scenarios': {'normal_day': 196.28, 'peak_day': 234.54, 'complex_spike': 185.41, 'uneven_wave': 204.36},
    'tolerance': 0.005,
}

TABLE12_COLUMNS = [
    ('objective_total', 'Целевая функция'),
    ('avg_wait', 'Среднее ожидание, слот'),
    ('backlog', 'Хвост очереди'),
    ('cost', 'Затраты'),
    ('sla_viol_rate_pct', 'Нарушения SLA, %'),
]

METRIC_KEYS = ['objective_total', 'objective_mean', 'objective_cvar', 'cost', 'sla_viol_rate_pct', 'avg_wait', 'backlog']
METRIC_LABELS = {
    'gbest': 'F(gbest) — лучшее значение роя',
    'objective_total': 'F_total (отчётное, повторная оценка)',
    'objective_mean': 'E[F]',
    'objective_cvar': 'CVaR₀,₉',
    'cost': 'Затраты',
    'sla_viol_rate_pct': 'Нарушения SLA, %',
    'avg_wait': 'Среднее ожидание, слот',
    'backlog': 'Хвост очереди',
    'evals': 'Вычислений F',
}


# ---------------------------------------------------------------- конфигурация

def default_config_dict() -> dict[str, Any]:
    return yaml.safe_load(DEFAULT_CONFIG_PATH.read_text(encoding='utf-8'))


def default_params(config_dict: dict[str, Any] | None = None) -> dict[str, Any]:
    """Значения формы по умолчанию — строго из default_config.yaml (через load_config_data)."""
    cfg = load_config_data(copy.deepcopy(config_dict or default_config_dict()))
    return {
        'lambda_cvar': float(cfg.lambda_cvar),
        'risk_alpha': float(cfg.risk_alpha),
        'particles': int(cfg.bpso.particles),
        'iterations': int(cfg.bpso.iterations),
        'inertia': float(cfg.bpso.inertia),
        'c1': float(cfg.bpso.c1),
        'c2': float(cfg.bpso.c2),
        'local_search_steps': int(cfg.bpso.local_search_steps),
        'seed': int(cfg.bpso.seed),
    }


def default_request() -> dict[str, Any]:
    p = default_params()
    return {
        'strategies': list(DEFAULT_STRATEGIES),
        'params': {k: v for k, v in p.items() if k != 'seed'},
        'seeds': [p['seed']],
        'noise_reevals': 100,
        'landscape_K': 20,
        'direction_seed': 0,
        'trace': True,
        'workload': None,
        'rastrigin': True,
    }


def build_config_dict(params: dict[str, Any], workload: dict[str, Any] | None = None, seed: int | None = None) -> dict[str, Any]:
    """Полная конфигурация расчёта (YAML-эквивалент) по параметрам формы."""
    raw = rc_workload.apply_workload(default_config_dict(), workload)
    raw['lambda_cvar'] = float(params['lambda_cvar'])
    raw['risk_alpha'] = float(params['risk_alpha'])
    bpso = dict(raw.get('bpso') or {})
    for key in ('particles', 'iterations', 'local_search_steps'):
        bpso[key] = int(params[key])
    for key in ('inertia', 'c1', 'c2'):
        bpso[key] = float(params[key])
    if seed is not None:
        bpso['seed'] = int(seed)
    raw['bpso'] = bpso
    return raw


def equal_budget_iterations(hybrid_evals: int, particles: int) -> int:
    """Число итераций BPSO без ЛП (P·(1+T) вычислений F), чтобы вычислений было не меньше, чем у гибрида: T = ⌈evals/P⌉ − 1.
    Точное равенство недостижимо (у гибрида evals по seed кратно 10, у чистого BPSO — P), расхождение < P."""
    return max(1, -(-int(hybrid_evals) // int(particles)) - 1)


def make_cfg(config_dict: dict[str, Any], seed: int | None = None, local_search_steps: int | None = None,
             iterations: int | None = None) -> PlannerConfig:
    cfg = load_config_data(copy.deepcopy(config_dict))
    if iterations is not None:
        cfg.bpso.iterations = int(iterations)
    if seed is not None:
        cfg.bpso.seed = int(seed)
    if local_search_steps is not None:
        cfg.bpso.local_search_steps = int(local_search_steps)
    return cfg


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=_json_default)


def _json_default(o: Any) -> Any:
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


# Хеш запроса: одинаковые параметры → одинаковый хеш (используется для кеша и сверки прогонов).
def config_hash(request: dict[str, Any]) -> str:
    """sha256 канонического JSON всего, что влияет на результат расчёта."""
    payload = {
        'config': build_config_dict(request['params'], request.get('workload')),
        'strategies': sorted(request['strategies'], key=STRATEGY_ORDER.index),
        'seeds': list(request['seeds']),
        'noise_reevals': int(request.get('noise_reevals', 0)),
        'landscape_K': int(request.get('landscape_K', 20)),
        'direction_seed': int(request.get('direction_seed', 0)),
        'trace': bool(request.get('trace', True)),
        'rastrigin': bool(request.get('rastrigin', True)),
        'rc_version': RC_VERSION,
    }
    return hashlib.sha256(canonical_json(payload).encode('utf-8')).hexdigest()


def is_reference_setup(request: dict[str, Any]) -> bool:
    """Параметры совпадают с записью (YAML, seed 42, нагрузка гл. 4) — сравнение с табл. 13 применимо."""
    d = default_params()
    p = request['params']
    same = all(abs(float(p[k]) - float(d[k])) < 1e-12 for k in p if k in d)
    return (same and not rc_workload.is_modified(request.get('workload'))
            and bool(request['seeds']) and int(request['seeds'][0]) == 42)


def hybrid_eval_bound(P: int, T: int, ls: int) -> int:
    """Строгая верхняя граница числа вычислений F одного прогона гибридной BPSO.

    По коду ``traced_bpso``: P оценок на инициализации, затем на каждой из T итераций
    по одной оценке новой позиции каждой частицы и, если позиция улучшила личный лучший,
    ещё ``local_search_steps`` оценок. Локальный поиск вызывается не чаще одного раза
    на частицу на итерацию. Повторная оценка итогового плана в конце в счётчик ``evals``
    не входит. Итого: evals ≤ P + P·T + P·T·ls = P·(1 + T·(1+ls)).
    Та же граница покрывает ``bpso_pure_eq`` и случайный поиск: их бюджет берётся из
    числа вычислений гибрида на том же seed, а у чистого BPSO без ЛП
    T_eq = ⌈evals_гибрида/P⌉ − 1 ≤ T·(1+ls), вычислений P·(1+T_eq) ≤ P·(1 + T·(1+ls)).
    """
    return int(P) * (1 + int(T) * (1 + int(ls)))


def _evals_total(request: dict[str, Any], hybrid_cost: float) -> int:
    """Сумма по выбранным стратегиям, seed, повторным оценкам и срезу ландшафта."""
    p = request['params']
    P, T = int(p['particles']), int(p['iterations'])
    reps = len(request['seeds'])
    strategies = set(request['strategies'])
    total = 0.0
    if 'hybrid_bpso' in strategies or strategies & BUDGET_FROM_HYBRID:
        total += hybrid_cost * reps
    # стратегии с бюджетом гибрида: тот же объём (если гибрида нет в наборе, его число вычислений считается отдельно — учтено выше)
    total += hybrid_cost * reps * len(strategies & BUDGET_FROM_HYBRID)
    if 'bpso_pure' in strategies:
        total += P * (1 + T) * reps
    total += 2 * reps * len(strategies & {'greedy', 'conservative'})
    total += int(request.get('noise_reevals', 0)) * len(strategies)
    if strategies & SWARM_STRATEGIES and request.get('trace', True):
        k = int(request.get('landscape_K', 20))
        total += (k + 1) ** 2
    return int(math.ceil(total))


def estimate_evals(request: dict[str, Any]) -> int:
    """Оценка числа вычислений F для показа времени (множитель ЛП 0,1). Не граница лимита."""
    p = request['params']
    P, T, ls = int(p['particles']), int(p['iterations']), int(p['local_search_steps'])
    return _evals_total(request, P * (1 + T * (1 + ls * 0.1)))


def bound_evals(request: dict[str, Any]) -> int:
    """Строгая верхняя граница числа вычислений F — для проверки лимита RC_MAX_EVALS."""
    p = request['params']
    P, T, ls = int(p['particles']), int(p['iterations']), int(p['local_search_steps'])
    return _evals_total(request, hybrid_eval_bound(P, T, ls))


def environment() -> dict[str, Any]:
    return {
        'python': platform.python_version(),
        'numpy': np.__version__,
        'platform': platform.platform(),
        'app_version': _app_version(),
        'git_commit': _git_commit(),
        'rc_version': RC_VERSION,
        'tested': {'python': TESTED_PYTHON, 'numpy': TESTED_NUMPY},
        'optimize_sha256_ok': optimize_sha256() == OPTIMIZE_SHA256,
    }


def optimize_sha256() -> str:
    return hashlib.sha256(OPTIMIZE_PATH.read_bytes()).hexdigest()


def _app_version() -> str:
    return '0.6.2'  # версия FastAPI-приложения из app/main.py (импорт main ради строки не делаем)


def _git_commit() -> str | None:
    root = Path(__file__).resolve().parents[3]
    head = root / '.git' / 'HEAD'
    try:
        ref = head.read_text(encoding='utf-8').strip()
        if ref.startswith('ref:'):
            ref_path = root / '.git' / ref.split(' ', 1)[1]
            if ref_path.exists():
                return ref_path.read_text(encoding='utf-8').strip()[:12]
            packed = root / '.git' / 'packed-refs'
            if packed.exists():
                name = ref.split(' ', 1)[1]
                for line in packed.read_text(encoding='utf-8').splitlines():
                    if line.endswith(' ' + name):
                        return line.split(' ')[0][:12]
            return None
        return ref[:12]
    except OSError:
        return None


# ---------------------------------------------------------------- метрики

def metrics_row(cfg: PlannerConfig, bundle, scenario_metrics) -> dict[str, Any]:
    """Метрики плана в тех же единицах, что MetaPlanner Console и таблица 13.

    SLA % считается как в ``metaplanner_service._enrich_summary``:
    100 · sla_viol / Σ_s p_s · demand_s (сверено тестом).
    """
    probs = np.array([float(s.probability) for s in cfg.scenarios], dtype=float)
    probs = probs / probs.sum()
    demand = []
    for s in cfg.scenarios:
        demand.append(sum(int(v) for c in cfg.ticket_classes for v in s.arrivals_by_class.get(c.id, [])))
    weighted_demand = float(np.dot(probs, np.array(demand, dtype=float)))
    row = asdict(bundle)
    row['sla_viol_rate_pct'] = 100.0 * float(row['sla_viol']) / max(weighted_demand, 1.0)
    row['scenarios'] = {sm.scenario_id: float(sm.objective) for sm in scenario_metrics}
    return row


# ---------------------------------------------------------------- BPSO (реплика optimize)

def _diversity(pos: np.ndarray, gbest: np.ndarray) -> dict[str, float]:
    P, n = pos.shape
    ones = pos.sum(axis=0, dtype=np.int64)
    pair_total = float(np.sum(ones * (P - ones)))
    pairs = P * (P - 1) / 2
    p = ones / P
    with np.errstate(divide='ignore', invalid='ignore'):
        h = -(p * np.log2(p) + (1 - p) * np.log2(1 - p))
    h = np.nan_to_num(h)
    return {
        'D_H': (pair_total / pairs) / n if pairs else 0.0,
        'D_g': float(np.mean(np.sum(pos != gbest, axis=1))) / n,
        'H': float(h.mean()),
    }


# Ключевая функция контура: BPSO с покадровой трассой. Порядок вызовов ГСЧ обязан
# совпадать с app/metaplanner/optimize.py::optimize() — иначе разойдутся числа таблицы 13.
# Скорость: v = w·v + c1·r1·(pbest − x) + c2·r2·(gbest − x); позиция: x = [rand < sigmoid(v)].
# Улучшение личного рекорда частицы дополнительно шлифуется локальным поиском (гибрид).
def traced_bpso(cfg: PlannerConfig, *, on_iteration: Callable[[dict], None] | None = None,
                keep_positions: bool = False) -> dict[str, Any]:
    """Реплика optimize() с трассировкой. Порядок вызовов rng — тот же, что в optimize()."""
    rng = np.random.default_rng(cfg.bpso.seed)
    codec = PlanCodec(cfg)
    n = codec.total_size
    particles = cfg.bpso.particles
    velocity = rng.normal(0.0, 0.5, size=(particles, n))
    positions = np.zeros((particles, n), dtype=np.int8)

    seeds = [build_greedy_vector(cfg, codec), build_conservative_vector(cfg, codec)]
    for i in range(particles):
        if i < len(seeds):
            positions[i] = seeds[i]
        else:
            positions[i] = codec.random_vector(rng)

    personal_best = positions.copy()
    personal_scores = np.full(particles, np.inf)
    global_best = positions[0].copy()
    global_score = float('inf')
    current = np.zeros(particles)
    evals = 0
    init_best_index = 0

    for i in range(particles):
        metrics, _, _ = evaluate_vector(cfg, positions[i], codec, rng)
        evals += 1
        personal_scores[i] = metrics.objective_total
        current[i] = metrics.objective_total
        if metrics.objective_total < global_score:
            global_score = metrics.objective_total
            global_best = positions[i].copy()
            init_best_index = i

    history: list[dict[str, Any]] = []
    pos_hist: list[np.ndarray] = []
    gbest_hist: list[np.ndarray] = []
    cur_hist: list[np.ndarray] = []

    def snapshot(it: int, ls_calls: int) -> dict[str, Any]:
        frame = {
            'iteration': it,
            'gbest': float(global_score),
            'pbest_mean': float(np.mean(personal_scores)),
            'cur_mean': float(np.mean(current)),
            'cur_min': float(np.min(current)),
            'vabs': float(np.abs(velocity).mean()),
            'evals': int(evals),
            'ls_calls': int(ls_calls),
            **_diversity(positions, global_best),
        }
        history.append(frame)
        if keep_positions:
            pos_hist.append(positions.copy())
            gbest_hist.append(global_best.copy())
            cur_hist.append(current.copy())
        if on_iteration is not None:
            on_iteration(frame)
        return frame

    snapshot(0, 0)
    initial_gbest = float(global_score)
    improvements = 0
    last_improvement = 0

    for it in range(1, cfg.bpso.iterations + 1):
        ls_calls = 0
        before = global_score
        for i in range(particles):
            r1 = rng.random(n)
            r2 = rng.random(n)
            velocity[i] = (
                cfg.bpso.inertia * velocity[i]
                + cfg.bpso.c1 * r1 * (personal_best[i] - positions[i])
                + cfg.bpso.c2 * r2 * (global_best - positions[i])
            )
            probability = sigmoid(velocity[i])
            positions[i] = (rng.random(n) < probability).astype(np.int8)

            metrics, _, _ = evaluate_vector(cfg, positions[i], codec, rng)
            evals += 1
            score = metrics.objective_total
            if score < personal_scores[i]:
                positions[i], score = local_search(cfg, codec, positions[i], score, rng)
                evals += cfg.bpso.local_search_steps
                ls_calls += 1
                personal_best[i] = positions[i].copy()
                personal_scores[i] = score
                if score < global_score:
                    global_score = score
                    global_best = positions[i].copy()
            current[i] = score
        if global_score < before:
            improvements += 1
            last_improvement = it
        snapshot(it, ls_calls)

    # как в optimize(): повторная оценка gbest тем же (продолженным) потоком ГСЧ
    best_metrics, scenario_metrics, tensors = evaluate_vector(cfg, global_best, codec, rng)

    stagnation = None
    last = 0
    for frame in history[1:]:
        if frame['gbest'] < history[frame['iteration'] - 1]['gbest']:
            last = frame['iteration']
        if frame['iteration'] - last >= 10:
            stagnation = frame['iteration']
            break

    out = {
        'best_vector': global_best.astype(int).tolist(),
        'gbest': float(global_score),
        'initial_gbest': initial_gbest,
        'init_best_index': int(init_best_index),
        'metrics': metrics_row(cfg, best_metrics, scenario_metrics),
        'evals': int(evals),
        'improvements': int(improvements),
        'last_improvement_iter': int(last_improvement),
        'stagnation_first_iter': stagnation,
        'history': history,
        'n_dims': int(n),
        '_tensors': tensors,
        '_scenario_metrics': scenario_metrics,
        '_best_metrics': best_metrics,
    }
    if keep_positions:
        out['_positions'] = np.stack(pos_hist)
        out['_gbest_vectors'] = np.stack(gbest_hist)
        out['_current'] = np.stack(cur_hist)
    return out


def evaluate_plan(cfg: PlannerConfig, vector, rng_seed: int):
    codec = PlanCodec(cfg)
    return evaluate_vector(cfg, np.asarray(vector, dtype=np.int8), codec, np.random.default_rng(rng_seed))


def baseline(cfg: PlannerConfig, strategy: str) -> dict[str, Any]:
    """Жадная/консервативная: как ``metaplanner_service._evaluate_baseline`` (rng = default_rng(seed))."""
    codec = PlanCodec(cfg)
    vec = build_greedy_vector(cfg, codec) if strategy == 'greedy' else build_conservative_vector(cfg, codec)
    bundle, scen, tensors = evaluate_vector(cfg, vec, codec, np.random.default_rng(cfg.bpso.seed))
    return {
        'best_vector': np.asarray(vec).astype(int).tolist(),
        'gbest': None,
        'metrics': metrics_row(cfg, bundle, scen),
        'evals': 1,
        '_tensors': tensors, '_scenario_metrics': scen, '_best_metrics': bundle,
    }


# Случайный поиск с тем же бюджетом вычислений F, что у гибрида, — контроль «а не повезло ли рою».
def random_search(cfg: PlannerConfig, budget: int, *, on_progress: Callable[[int, float], None] | None = None) -> dict[str, Any]:
    """N случайных планов ``codec.random_vector(rng)``; лучший план повторно оценивается тем же потоком,
    как итог optimize(). N = числу вычислений F гибридного прогона с тем же seed."""
    rng = np.random.default_rng(cfg.bpso.seed)
    codec = PlanCodec(cfg)
    best_vec, best = None, float('inf')
    hist = []
    for k in range(int(budget)):
        vec = codec.random_vector(rng)
        m, _, _ = evaluate_vector(cfg, vec, codec, rng)
        if m.objective_total < best:
            best, best_vec = m.objective_total, vec.copy()
        if (k + 1) % 50 == 0 or k + 1 == budget:
            hist.append({'evals': k + 1, 'gbest': float(best)})
            if on_progress:
                on_progress(k + 1, float(best))
    bundle, scen, tensors = evaluate_vector(cfg, best_vec, codec, rng)
    return {
        'best_vector': best_vec.astype(int).tolist(),
        'gbest': float(best),
        'metrics': metrics_row(cfg, bundle, scen),
        'evals': int(budget),
        'history_evals': hist,
        '_tensors': tensors, '_scenario_metrics': scen, '_best_metrics': bundle,
    }


def noise_reevals(cfg: PlannerConfig, vector, k: int) -> dict[str, Any]:
    """Повторные оценки одного плана с default_rng(0..K−1) (как noise_check.py)."""
    codec = PlanCodec(cfg)
    vec = np.asarray(vector, dtype=np.int8)
    vals = [evaluate_vector(cfg, vec, codec, np.random.default_rng(s))[0].objective_total for s in range(int(k))]
    d = rc_stats.describe(vals)
    d['values'] = [float(v) for v in vals]
    return d


# Двумерный срез ландшафта F_total вокруг найденного плана (для рисунков приложения Ж).
def landscape(cfg: PlannerConfig, vector, K: int = 20, direction_seed: int = 0, eval_seed: int = 42) -> dict[str, Any]:
    """Срез ландшафта около плана (как landscape_slice.py): (K+1)² точек, ГСЧ eval_seed в каждой точке."""
    codec = PlanCodec(cfg)
    g = np.asarray(vector, dtype=np.int8)
    perm = np.random.default_rng(direction_seed).permutation(len(g))
    D1, D2 = perm[:K], perm[K:2 * K]
    Z = np.zeros((K + 1, K + 1))
    for a in range(K + 1):
        for b in range(K + 1):
            v = g.copy()
            v[D1[:a]] ^= 1
            v[D2[:b]] ^= 1
            Z[a, b] = evaluate_vector(cfg, v, codec, np.random.default_rng(eval_seed))[0].objective_total
    am = [int(x) for x in np.unravel_index(Z.argmin(), Z.shape)]
    return {'K': int(K), 'direction_seed': int(direction_seed), 'eval_seed': int(eval_seed),
            'D1': D1.tolist(), 'D2': D2.tolist(), 'Z': Z.tolist(),
            'z00': float(Z[0, 0]), 'zmin': float(Z.min()), 'zmax': float(Z.max()), 'argmin': am}


def pca_projection(positions: np.ndarray, gbest_vectors: np.ndarray, current: np.ndarray) -> dict[str, Any]:
    """PCA-проекция позиций частиц (как make_figures.py): SVD центрированной матрицы всех кадров."""
    It, P, n = positions.shape
    flat = positions.reshape(-1, n).astype(float)
    mu = flat.mean(0)
    _, S, Vt = np.linalg.svd(flat - mu, full_matrices=False)
    evr = S ** 2 / np.sum(S ** 2)
    Y = ((flat - mu) @ Vt[:2].T).reshape(It, P, 2)
    G = (gbest_vectors.astype(float) - mu) @ Vt[:2].T
    return {
        'explained': [float(evr[0]), float(evr[1])],
        'Y': np.round(Y, 5).tolist(),
        'F': np.round(current, 5).tolist(),
        'gbest': np.round(G, 5).tolist(),
        'iterations': int(It - 1), 'particles': int(P),
    }


def rastrigin(x: np.ndarray) -> np.ndarray:
    x = np.atleast_2d(x)
    return 10 * x.shape[1] + np.sum(x ** 2 - 10 * np.cos(2 * np.pi * x), axis=1)


def rastrigin_pso(w: float = 0.72, c1: float = 1.60, c2: float = 1.70, particles: int = 20, iterations: int = 35,
                  seed: int = 42, grid: int = 61) -> dict[str, Any]:
    """Непрерывный PSO на функции Растригина (как pso_test.py): иллюстрация динамики роя, не оптимизация плана."""
    LB, UB = -5.12, 5.12
    VMAX = 0.2 * (UB - LB)
    rng = np.random.default_rng(seed)
    P = int(particles)
    x = rng.uniform(LB, UB, size=(P, 2))
    v = rng.uniform(-VMAX, VMAX, size=(P, 2))
    f = rastrigin(x)
    pb, pf = x.copy(), f.copy()
    g = pb[np.argmin(pf)].copy()
    gf = pf.min()
    hist = [dict(x=x.copy(), f=f.copy(), g=g.copy(), gf=float(gf))]
    for _ in range(1, int(iterations) + 1):
        r1 = rng.random((P, 2))
        r2 = rng.random((P, 2))
        v = w * v + c1 * r1 * (pb - x) + c2 * r2 * (g - x)
        v = np.clip(v, -VMAX, VMAX)
        x = np.clip(x + v, LB, UB)
        f = rastrigin(x)
        imp = f < pf
        pb[imp] = x[imp]
        pf[imp] = f[imp]
        if pf.min() < gf:
            gf = pf.min()
            g = pb[np.argmin(pf)].copy()
        hist.append(dict(x=x.copy(), f=f.copy(), g=g.copy(), gf=float(gf)))
    X = np.stack([h['x'] for h in hist])
    div = [float(np.mean(np.linalg.norm(h['x'] - h['x'].mean(0), axis=1))) for h in hist]
    gx = np.linspace(LB, UB, grid)
    GX, GY = np.meshgrid(gx, gx)
    Z = rastrigin(np.c_[GX.ravel(), GY.ravel()]).reshape(GX.shape)
    return {
        'params': dict(w=w, c1=c1, c2=c2, particles=P, iterations=int(iterations), seed=int(seed), vmax=VMAX, bounds=[LB, UB]),
        'X': np.round(X, 5).tolist(),
        'F': np.round(np.stack([h['f'] for h in hist]), 5).tolist(),
        'G': np.round(np.stack([h['g'] for h in hist]), 6).tolist(),
        'gbest': [h['gf'] for h in hist],
        'diversity': div,
        'grid': {'x': np.round(gx, 4).tolist(), 'Z': np.round(Z, 3).tolist()},
    }


# ---------------------------------------------------------------- стратегии и эксперимент

# Запуск одной стратегии (greedy / conservative / hybrid_bpso / bpso_pure / bpso_pure_eq / random_search) для одного seed.
def run_strategy(config_dict: dict[str, Any], strategy: str, seed: int, *, budget: int | None = None,
                 on_iteration: Callable[[dict], None] | None = None, keep_positions: bool = False) -> dict[str, Any]:
    if strategy not in STRATEGIES:
        raise ValueError(f'Неизвестная стратегия: {strategy}')
    if strategy == 'hybrid_bpso':
        cfg = make_cfg(config_dict, seed=seed)
        return traced_bpso(cfg, on_iteration=on_iteration, keep_positions=keep_positions)
    if strategy == 'bpso_pure':
        cfg = make_cfg(config_dict, seed=seed, local_search_steps=0)
        return traced_bpso(cfg, on_iteration=on_iteration, keep_positions=keep_positions)
    cfg = make_cfg(config_dict, seed=seed)
    if strategy in BUDGET_FROM_HYBRID and budget is None:
        budget = traced_bpso(make_cfg(config_dict, seed=seed))['evals']
    if strategy == 'bpso_pure_eq':
        return traced_bpso(make_cfg(config_dict, seed=seed, local_search_steps=0, iterations=equal_budget_iterations(budget, int(cfg.bpso.particles))),
                           on_iteration=on_iteration, keep_positions=False)
    if strategy == 'random_search':
        return random_search(cfg, budget)
    return baseline(cfg, strategy)


def public(result: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in result.items() if not k.startswith('_')}


# Эталонная таблица сравнения стратегий (seed 42) — то, что сверяет команда verify.
def table12(config_dict: dict[str, Any] | None = None, seed: int = 42) -> dict[str, Any]:
    """Детерминированный режим «Воспроизвести таблицу 13»: одна точка, ГСЧ ровно как в приложении."""
    config_dict = config_dict or default_config_dict()
    t0 = time.perf_counter()
    rows = {}
    full = {}
    for strategy in TABLE12_STRATEGIES:
        res = run_strategy(config_dict, strategy, seed)
        full[strategy] = res
        rows[strategy] = res['metrics']
    elapsed = time.perf_counter() - t0
    return {'rows': table12_rows(rows), 'raw': rows, 'elapsed_s': elapsed,
            'hybrid': public(full['hybrid_bpso']), 'results': full}


def table12_rows(raw: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for strategy in TABLE12_STRATEGIES:
        if strategy not in raw:
            continue
        m = raw[strategy]
        row = {'strategy': strategy, 'method': STRATEGIES[strategy].get('short', STRATEGIES[strategy]['label'])}
        for key, _ in TABLE12_COLUMNS:
            row[key] = round(float(m[key]), 2)
        row['exact'] = {key: float(m[key]) for key, _ in TABLE12_COLUMNS + [('objective_mean', ''), ('objective_cvar', '')]}
        out.append(row)
    return out


def compare_reference(raw: dict[str, dict[str, Any]]) -> dict[str, Any]:
    tol = REFERENCE['tolerance']
    deviations = []
    for strategy, ref in REFERENCE['table12'].items():
        if strategy not in raw:
            deviations.append({'strategy': strategy, 'metric': '*', 'reason': 'стратегия не считалась'})
            continue
        for key, expected in ref.items():
            got = round(float(raw[strategy][key]), 2)
            if abs(got - expected) > tol:
                deviations.append({'strategy': strategy, 'metric': key, 'expected': expected, 'got': got})
    return {'table12': not deviations, 'deviations': deviations}


def summarize(per_seed: list[dict[str, Any]], strategy: str) -> dict[str, Any]:
    out = {}
    if strategy in BPSO_RESULT_STRATEGIES or strategy == 'random_search':
        out['gbest'] = rc_stats.describe([r['gbest'] for r in per_seed])
    for key in METRIC_KEYS:
        out[key] = rc_stats.describe([r['metrics'][key] for r in per_seed])
    out['evals'] = rc_stats.describe([r['evals'] for r in per_seed])
    return out


# Полный эксперимент: стратегии × seed, статистика по seed (stats.py), кадры для UI.
def run_experiment(request: dict[str, Any], *, on_frame: Callable[[dict], None] | None = None,
                   on_progress: Callable[[dict], None] | None = None) -> dict[str, Any]:
    """Полный прогон: стратегии × seed-набор, статистика, шум повторной оценки, PCA, срез, Растригин.

    seed внутри одного прогона не распараллеливается (порядок обращений к потоку ГСЧ определяет результат).
    """
    t_start = time.perf_counter()
    config_dict = build_config_dict(request['params'], request.get('workload'))
    strategies = [s for s in EXEC_ORDER if s in request['strategies']]
    seeds = [int(s) for s in request['seeds']]
    trace = bool(request.get('trace', True))
    per_seed: dict[str, list[dict[str, Any]]] = {s: [] for s in strategies}
    per_seed_time: list[float] = []
    analysis: dict[str, Any] = {'history': {}, 'pca': None, 'landscape': None, 'rastrigin': None}
    vectors: dict[str, dict[str, list[int]]] = {s: {} for s in strategies}
    positions_payload: dict[str, np.ndarray] = {}
    T = int(request['params']['iterations'])
    total_steps = len(seeds) * len(strategies)
    step = 0

    def progress(**kw):
        if on_progress:
            on_progress({'seed_total': len(seeds), 'strategy_total': len(strategies), 'iterations': T,
                         'elapsed_s': round(time.perf_counter() - t_start, 3), 'step': step, 'steps': total_steps, **kw})

    for si, seed in enumerate(seeds):
        t_seed = time.perf_counter()
        hybrid_evals = None
        for strategy in strategies:
            first = si == 0
            keep = trace and first and strategy in SWARM_STRATEGIES

            def frame_cb(frame, _strategy=strategy, _seed=seed, _si=si):
                payload = {'strategy': _strategy, 'seed': _seed, 'seed_index': _si, **frame}
                if on_frame and _strategy in SWARM_STRATEGIES:  # покадровая трасса — только у стратегий с графиками
                    on_frame(payload)
                progress(seed_index=_si, seed=_seed, strategy=_strategy, iteration=frame['iteration'], evals=frame['evals'], **iter_kw)

            budget = None
            iter_kw: dict[str, Any] = {}
            if strategy in BUDGET_FROM_HYBRID:
                if hybrid_evals is None:  # гибрид не выбран — его число вычислений считается один раз на seed
                    hybrid_evals = traced_bpso(make_cfg(config_dict, seed=seed))['evals']
                budget = hybrid_evals
                if strategy == 'bpso_pure_eq':
                    iter_kw = {'iterations': equal_budget_iterations(budget, int(request['params']['particles']))}
            progress(seed_index=si, seed=seed, strategy=strategy, iteration=0, evals=0, **iter_kw)
            res = run_strategy(config_dict, strategy, seed, budget=budget,
                               on_iteration=frame_cb if strategy in SWARM_STRATEGIES | {'bpso_pure_eq'} else None,
                               keep_positions=keep)
            if strategy == 'hybrid_bpso':
                hybrid_evals = res['evals']
            row = {'seed': seed, 'gbest': res.get('gbest'), 'evals': res['evals'], 'metrics': res['metrics']}
            if strategy == 'bpso_pure_eq':
                row['iterations'] = int(iter_kw['iterations'])
                row['budget_hybrid_evals'] = int(budget)
            if strategy in BPSO_RESULT_STRATEGIES:
                row.update(improvements=res['improvements'], last_improvement_iter=res['last_improvement_iter'],
                           initial_gbest=res['initial_gbest'], init_best_index=res['init_best_index'],
                           stagnation_first_iter=res['stagnation_first_iter'],
                           gbest_history=[h['gbest'] for h in res['history']])
                if first and strategy in SWARM_STRATEGIES:
                    analysis['history'][strategy] = res['history']
            if strategy == 'random_search':
                row['gbest_history_evals'] = res.get('history_evals')
            per_seed[strategy].append(row)
            vectors[strategy][str(seed)] = res['best_vector']
            if keep:
                positions_payload[f'{strategy}_positions'] = np.packbits(res['_positions'].astype(np.uint8), axis=-1)
                positions_payload[f'{strategy}_gbest'] = np.packbits(res['_gbest_vectors'].astype(np.uint8), axis=-1)
                positions_payload[f'{strategy}_current'] = res['_current']
                if strategy == 'hybrid_bpso' or analysis['pca'] is None:
                    pca = pca_projection(res['_positions'], res['_gbest_vectors'], res['_current'])
                    pca['strategy'] = strategy
                    analysis['pca'] = pca
            step += 1
        per_seed_time.append(time.perf_counter() - t_seed)

    results: dict[str, Any] = {}
    first_seed = seeds[0]
    noise_k = int(request.get('noise_reevals', 0))
    for strategy in strategies:
        entry = {'label': STRATEGIES[strategy]['label'], 'extra': STRATEGIES[strategy]['extra'],
                 'per_seed': per_seed[strategy], 'summary': summarize(per_seed[strategy], strategy)}
        if noise_k > 0:
            progress(seed_index=len(seeds) - 1, seed=first_seed, strategy=strategy, iteration=T, evals=0, phase='noise')
            cfg = make_cfg(config_dict, seed=first_seed)
            entry['noise'] = noise_reevals(cfg, vectors[strategy][str(first_seed)], noise_k)
        results[strategy] = entry

    swarm = [s for s in ('hybrid_bpso', 'bpso_pure') if s in strategies]  # срез строится по плану трассируемой стратегии
    if trace and swarm:
        progress(seed_index=len(seeds) - 1, seed=first_seed, strategy=swarm[0], iteration=T, evals=0, phase='landscape')
        cfg = make_cfg(config_dict, seed=first_seed)
        land = landscape(cfg, vectors[swarm[0]][str(first_seed)], K=int(request.get('landscape_K', 20)),
                         direction_seed=int(request.get('direction_seed', 0)))
        land['strategy'] = swarm[0]
        land['seed'] = first_seed
        analysis['landscape'] = land
    if request.get('rastrigin', True) and trace:
        p = request['params']
        analysis['rastrigin'] = rastrigin_pso(w=float(p['inertia']), c1=float(p['c1']), c2=float(p['c2']),
                                              particles=int(p['particles']), iterations=int(p['iterations']), seed=first_seed)

    comparisons = []
    if 'greedy' in results:
        for strategy in strategies:
            if strategy == 'greedy':
                continue
            d = rc_stats.welch_diff([r['metrics']['objective_total'] for r in per_seed[strategy]],
                                    [r['metrics']['objective_total'] for r in per_seed['greedy']])
            comparisons.append({'a': strategy, 'b': 'greedy', 'metric': 'objective_total', 'welch': d})
    # пара «гибрид − BPSO без ЛП»: основная — с равным бюджетом (a − b, непарный Уэлч); неравный бюджет (P·(1+T)) — дополнительная
    for other, budget_kind in (('bpso_pure_eq', 'equal'), ('bpso_pure', 'unequal')):
        if 'hybrid_bpso' in results and other in results:
            for metric in ('gbest', 'objective_total'):
                get = (lambda r: r['gbest']) if metric == 'gbest' else (lambda r: r['metrics']['objective_total'])
                d = rc_stats.welch_diff([get(r) for r in per_seed['hybrid_bpso']], [get(r) for r in per_seed[other]])
                comparisons.append({'a': 'hybrid_bpso', 'b': other, 'metric': metric, 'welch': d, 'budget': budget_kind,
                                    'primary': budget_kind == 'equal'})
    if 'hybrid_bpso' in results and 'random_search' in results:
        # одинаковый бюджет вычислений F на каждом seed — обе метрики, как для пары hybrid − pure
        for metric in ('gbest', 'objective_total'):
            get = (lambda r: r['gbest']) if metric == 'gbest' else (lambda r: r['metrics']['objective_total'])
            d = rc_stats.welch_diff([get(r) for r in per_seed['hybrid_bpso']], [get(r) for r in per_seed['random_search']])
            comparisons.append({'a': 'hybrid_bpso', 'b': 'random_search', 'metric': metric, 'welch': d, 'budget': 'equal', 'primary': False})

    table = None
    matches = {'table12': False, 'deviations': [], 'applicable': False}
    if first_seed == seeds[0] and set(TABLE12_STRATEGIES) <= set(strategies):
        raw = {s: per_seed[s][0]['metrics'] for s in TABLE12_STRATEGIES}
        table = table12_rows(raw)
        if is_reference_setup(request):
            matches = {**compare_reference(raw), 'applicable': True}
    return {
        'config': config_dict,
        'results': results,
        'comparisons': comparisons,
        'deterministic_table12': table,
        'matches_reference': matches,
        'analysis': analysis,
        'vectors': vectors,
        'timing': {'total_s': time.perf_counter() - t_start, 'per_seed_s': per_seed_time},
        '_positions': positions_payload,
    }


def format_console(result: dict[str, Any]) -> str:
    """Текстовый вывод (как CLI `run`), кладётся в ZIP как console.txt."""
    lines = []
    m = result.get('matches_reference') or {}
    for strategy in STRATEGY_ORDER:
        r = result['results'].get(strategy)
        if not r:
            continue
        s = r['summary']
        rep = s['objective_total']
        line = f"{strategy:14s} n={rep['n']:2d}  F_total mean={rep['mean']:.2f}"
        if rep.get('sd') is not None:
            line += f" sd={rep['sd']:.2f} median={rep['median']:.2f} min={rep['min']:.2f} max={rep['max']:.2f}"
        if 'gbest' in s and s['gbest']['mean'] is not None:
            g = s['gbest']
            line += f" | gbest mean={g['mean']:.2f}" + (f" sd={g['sd']:.2f}" if g.get('sd') is not None else '')
        line += f" | evals≈{s['evals']['mean']:.0f}"
        lines.append(line)
        if r.get('noise'):
            nz = r['noise']
            sd = nz['sd'] if nz.get('sd') is not None else 0.0
            lines.append(f"{'':14s} повторная оценка плана ({nz['n']}×): {nz['mean']:.2f} ± {sd:.2f} ({nz['min']:.2f}–{nz['max']:.2f})")
    if result.get('deterministic_table12'):
        lines.append('Таблица 13 (seed ' + str(result['results'][next(iter(result['results']))]['per_seed'][0]['seed']) + '):')
        for row in result['deterministic_table12']:
            lines.append(f"  {row['method']:16s} F={row['objective_total']:.2f} wait={row['avg_wait']:.2f} "
                         f"backlog={row['backlog']:.2f} cost={row['cost']:.2f} SLA%={row['sla_viol_rate_pct']:.2f}")
    if m.get('applicable'):
        lines.append('Совпадение с запиской (табл. 13): ' + ('да' if m.get('table12') else 'нет'))
    return '\n'.join(lines) + '\n'


def python_info() -> str:
    return f"python {platform.python_version()} · numpy {np.__version__} · {sys.platform}"
