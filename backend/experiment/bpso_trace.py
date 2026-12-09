# -*- coding: utf-8 -*-
"""Трассировка роя BPSO модуля MetaPlanner (обёртка над engine.traced_bpso).

Цикл engine.traced_bpso повторяет optimize() строка в строку (parity-тест T-02);
сохраняются положения, скорости и значения критерия всех частиц на каждой итерации.
С ключом --check совпадение с optimize() проверяется ещё раз (assert)."""
import json

import numpy as np

from _common import out_dir, parser
from app.metaplanner.optimize import optimize
from app.research_contour import engine


def main():
    ap = parser(__doc__)
    ap.add_argument('--seeds', default='preset', help='«preset» (42, 1..10) или список через запятую')
    ap.add_argument('--check', action='store_true', help='сверить с optimize() (ещё ≈ 4 с)')
    args = ap.parse_args()
    OUT = out_dir(args.out)
    seeds = engine.PRESET_SEEDS if args.seeds == 'preset' else [int(s) for s in args.seeds.split(',')]
    cfg_dict = engine.default_config_dict()
    cfg = engine.make_cfg(cfg_dict)
    tr = engine.traced_bpso(cfg, keep_positions=True)
    if args.check:
        ref = optimize(engine.make_cfg(cfg_dict))
        assert abs(ref.best_metrics.objective_total - tr['metrics']['objective_total']) < 1e-9
        assert ref.best_vector == tr['best_vector']
    np.savez_compressed(OUT / 'bpso_trace.npz', pos=tr['_positions'], cur=tr['_current'],
                        gbest_vec=np.asarray(tr['best_vector'], dtype=np.int8))
    table = [dict(it=h['iteration'], gbest=h['gbest'], vabs=h['vabs'], evals=h['evals'], ls=h['ls_calls'],
                  hamming_pair=h['D_H'], hamming_gbest=h['D_g'], entropy=h['H'], cur_mean=h['cur_mean'],
                  cur_min=h['cur_min'], pbest_mean=h['pbest_mean']) for h in tr['history']]
    table[-1]['final_reeval'] = tr['metrics']['objective_total']
    multi = {}
    for s in seeds:
        hs = tr if s == cfg.bpso.seed else engine.traced_bpso(engine.make_cfg(cfg_dict, seed=s))
        multi[str(s)] = dict(gbest=[h['gbest'] for h in hs['history']], final=hs['metrics']['objective_total'])
    bm = {k: v for k, v in tr['metrics'].items() if k not in ('scenarios', 'sla_viol_rate_pct')}
    json.dump(dict(config=dict(particles=cfg.bpso.particles, iterations=cfg.bpso.iterations, inertia=cfg.bpso.inertia,
                               c1=cfg.bpso.c1, c2=cfg.bpso.c2, seed=cfg.bpso.seed,
                               local_search_steps=cfg.bpso.local_search_steps, risk_alpha=cfg.risk_alpha,
                               lambda_cvar=cfg.lambda_cvar, n_dims=tr['n_dims']),
                   reference_objective_total=tr['metrics']['objective_total'], reference_metrics=bm,
                   gbest=tr['gbest'], evals=tr['evals'], improvements=tr['improvements'],
                   last_improvement_iter=tr['last_improvement_iter'], history=table, multi_seed=multi),
              open(OUT / 'bpso_trace.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    mg = np.array([v['gbest'][-1] for v in multi.values()])
    mr = np.array([v['final'] for v in multi.values()])
    print(f"Трасса BPSO: P={cfg.bpso.particles}, итераций={cfg.bpso.iterations}, seed={cfg.bpso.seed}, n={tr['n_dims']}")
    print(f"Лучшее значение роя F(gbest) = {tr['gbest']:.3f}")
    print(f"Повторная оценка gbest (как в optimize) = {tr['metrics']['objective_total']:.3f}"
          + ('; совпадение с optimize(): да' if args.check else ''))
    print(f"Вычислений целевой функции: {tr['evals']}")
    if len(mg) > 1:
        print(f"{len(mg)} запусков (seed {', '.join(map(str, seeds))}): F(gbest) = {mg.mean():.2f} ± {mg.std(ddof=1):.2f}; "
              f"повторная оценка, медиана = {np.median(mr):.2f}")
    print(f"Результаты: {OUT / 'bpso_trace.json'}")


if __name__ == '__main__':
    main()
