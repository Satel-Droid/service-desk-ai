# -*- coding: utf-8 -*-
"""Демонстрационный непрерывный PSO на функции Растригина (2D) — обёртка над engine.rastrigin_pso.
Коэффициенты — как в default_config.yaml (w = 0,72; c1 = 1,60; c2 = 1,70; 20 частиц; 35 итераций; seed = 42).
Служит только для наглядной визуализации траекторий: иллюстрация динамики роя, не оптимизация плана."""
import json

import numpy as np

from _common import out_dir, parser
from app.research_contour.engine import rastrigin, rastrigin_pso  # noqa: F401  (rastrigin — для make_figures)

LB, UB = -5.12, 5.12


def main():
    ap = parser(__doc__)
    args = ap.parse_args()
    OUT = out_dir(args.out)
    r = rastrigin_pso()
    np.savez_compressed(OUT / 'pso_rastrigin.npz', X=np.asarray(r['X']), F=np.asarray(r['F']), G=np.asarray(r['G']))
    json.dump(dict(params=r['params'], gbest=r['gbest'], gbest_x=r['G'][-1], diversity=r['diversity']),
              open(OUT / 'pso_rastrigin.json', 'w'), indent=1)
    print('gbest', r['gbest'][-1], r['G'][-1], 'div0', r['diversity'][0], 'divT', r['diversity'][-1])


if __name__ == '__main__':
    main()
