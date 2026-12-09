"""CLI исследовательского контура: ``python -m app.research_contour.cli {verify|run|table12|figures|export}``.

Использует тот же модуль расчёта (engine.py), что API и UI-воркер, поэтому числа совпадают.
Контур не читает .env/access.dat и не требует ключей LLM.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import engine


def _p(x: float) -> str:
    return f'{x:.2f}'


def cmd_verify(args) -> int:
    t0 = time.perf_counter()
    res = engine.table12()
    raw = res['raw']
    cmp = engine.compare_reference(raw)
    golden = raw['hybrid_bpso']['objective_total']
    golden_ok = abs(golden - engine.REFERENCE['golden_objective_total']) <= 1e-9
    env = engine.environment()
    elapsed = time.perf_counter() - t0
    lam = engine.default_params()['lambda_cvar']
    line = (f"F_total={_p(golden)}  greedy={_p(raw['greedy']['objective_total'])}  "
            f"conservative={_p(raw['conservative']['objective_total'])}  (λ={lam:.2f})")
    ok = cmp['table12'] and golden_ok and env['optimize_sha256_ok']
    print(('OK  ' if ok else 'FAIL  ') + line)
    print(f"python {env['python']} · numpy {env['numpy']} · время {elapsed:.1f} с · rc {env['rc_version']}")
    if args.json:
        Path(args.json).write_text(json.dumps({'ok': ok, 'raw': raw, 'compare': cmp, 'environment': env,
                                               'elapsed_s': elapsed, 'golden_exact': golden}, ensure_ascii=False, indent=1,
                                              default=engine._json_default), encoding='utf-8')
    if not ok:
        print('Причина расхождения:')
        for d in cmp['deviations']:
            print(f"  {d['strategy']}.{d['metric']}: ожидалось {d.get('expected')}, получено {d.get('got')}")
        if not golden_ok:
            print(f"  F_total = {golden!r}, эталон {engine.REFERENCE['golden_objective_total']!r} (допуск 1e-9)")
        if env['numpy'] != engine.TESTED_NUMPY:
            print(f"  версия numpy {env['numpy']} отличается от проверенной {engine.TESTED_NUMPY}: "
                  'поток numpy.random.Generator между версиями не гарантирован (SPEC §12 R-1)')
        if env['python'] != engine.TESTED_PYTHON:
            print(f"  python {env['python']} (эталон получен на {engine.TESTED_PYTHON})")
        if not env['optimize_sha256_ok']:
            print('  app/metaplanner/optimize.py изменён (sha256 не совпадает) — реплика BPSO требует пересмотра')
        req = engine.default_request()
        print(f"  config_hash = {engine.config_hash(req)}")
        return 1
    return 0


def cmd_table12(args) -> int:
    res = engine.table12()
    cols = engine.TABLE12_COLUMNS
    print('Метод'.ljust(18) + ' | '.join(label for _, label in cols))
    for row in res['rows']:
        print(row['method'].ljust(18) + ' | '.join(_p(row[k]).rjust(len(label)) for k, label in cols))
    h = res['hybrid']
    print(f"Гибридная BPSO: E[F]={_p(h['metrics']['objective_mean'])}  CVaR={_p(h['metrics']['objective_cvar'])}  "
          f"gbest={_p(h['gbest'])}  вычислений={h['evals']}  последнее улучшение — итерация {h['last_improvement_iter']}")
    cmp = engine.compare_reference(res['raw'])
    print('Совпадает с запиской (табл. 13): ' + ('да' if cmp['table12'] else 'нет'))
    if args.json:
        out = {'rows': res['rows'], 'raw': res['raw'], 'matches': cmp,
               'hybrid': {k: v for k, v in h.items() if k != 'history'}, 'history': h['history']}
        Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=engine._json_default), encoding='utf-8')
    return 0 if cmp['table12'] else 1


def _parse_seeds(text: str) -> list[int]:
    if text == 'preset':
        return list(engine.PRESET_SEEDS)
    return [int(s) for s in text.split(',') if s.strip()]


def build_request(args) -> dict:
    req = engine.default_request()
    req['strategies'] = [s for s in engine.STRATEGY_ORDER if s in args.strategies.split(',')]
    unknown = set(args.strategies.split(',')) - set(engine.STRATEGIES)
    if unknown:
        raise SystemExit(f'Неизвестные стратегии: {", ".join(sorted(unknown))}')
    req['seeds'] = _parse_seeds(args.seeds)
    for key in ('lambda_cvar', 'risk_alpha', 'particles', 'iterations', 'inertia', 'c1', 'c2', 'local_search_steps'):
        v = getattr(args, key)
        if v is not None:
            req['params'][key] = v
    req['noise_reevals'] = args.noise_reevals
    req['landscape_K'] = args.landscape_k
    req['trace'] = not args.no_trace
    req['rastrigin'] = not args.no_trace
    if args.workload:
        req['workload'] = json.loads(args.workload)
    return req


def cmd_run(args) -> int:
    req = build_request(args)
    res = engine.run_experiment(req)
    res.pop('_positions', None)
    print(engine.format_console(res), end='')
    print(f"config_hash={engine.config_hash(req)}  время {res['timing']['total_s']:.1f} с")
    if args.json:
        Path(args.json).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=engine._json_default), encoding='utf-8')
    return 0


def cmd_figures(args) -> int:
    from . import figures
    if not figures.available():
        print('matplotlib не установлен: pip install -r requirements-research.txt (необязательный extra). '
              'В UI используйте кнопку «PNG» у графика.', file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else None
    from . import store
    paths = figures.save_all(args.run_id, out or (store.run_path(args.run_id) / 'exports' / 'figures'))
    for p in paths:
        print(p)
    return 0


def cmd_export(args) -> int:
    from . import store
    rec = store.read_run(args.run_id)
    if args.format == 'json':
        data = store.export_json(rec)
        name = f'run_{args.run_id}.json'
    elif args.format == 'csv':
        data = store.csv_summary(rec)
        name = f'summary_{args.run_id}.csv'
    else:
        console = (store.run_path(args.run_id) / 'console.txt')
        name, data = store.build_zip(args.run_id, None, console.read_text(encoding='utf-8') if console.exists() else '')
    out = Path(args.out or name)
    out.write_bytes(data)
    print(out)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog='python -m app.research_contour.cli', description='Исследовательский контур MetaPlanner')
    sub = ap.add_subparsers(dest='cmd', required=True)
    v = sub.add_parser('verify', help='контрольный прогон: F_total = 298,67 (код выхода 0/1)')
    v.add_argument('--json')
    t = sub.add_parser('table12', help='таблица 13 записки (детерминированный режим)')
    t.add_argument('--json')
    r = sub.add_parser('run', help='прогон стратегий по набору seed')
    r.add_argument('--strategies', default=','.join(engine.DEFAULT_STRATEGIES),
                   help='по умолчанию: строки табл. 13 + bpso_pure_eq (BPSO без ЛП с бюджетом гибрида на том же seed); bpso_pure — дополнительная пара с неравным бюджетом')
    r.add_argument('--seeds', default='42', help='список через запятую или «preset» (42,1..10)')
    for key, typ in (('lambda-cvar', float), ('risk-alpha', float), ('particles', int), ('iterations', int),
                     ('inertia', float), ('c1', float), ('c2', float), ('local-search-steps', int)):
        r.add_argument(f'--{key}', type=typ, dest=key.replace('-', '_'))
    r.add_argument('--noise-reevals', type=int, default=100)
    r.add_argument('--landscape-k', type=int, default=20)
    r.add_argument('--workload', help='JSON: {"scale":1.2,"probabilities":{...},"enabled":{...}}')
    r.add_argument('--no-trace', action='store_true')
    r.add_argument('--json')
    f = sub.add_parser('figures', help='серверные PNG (нужен matplotlib)')
    f.add_argument('run_id')
    f.add_argument('--out')
    e = sub.add_parser('export', help='экспорт записи журнала')
    e.add_argument('run_id')
    e.add_argument('--format', choices=['json', 'csv', 'zip'], default='zip')
    e.add_argument('--out')
    args = ap.parse_args(argv)
    return {'verify': cmd_verify, 'table12': cmd_table12, 'run': cmd_run, 'figures': cmd_figures,
            'export': cmd_export}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
