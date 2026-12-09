# -*- coding: utf-8 -*-
"""Разброс F_total при повторной оценке одного и того же плана (repair_plan использует ГСЧ).
Обёртка над engine.noise_reevals; план — gbest из bpso_trace.npz (или считается заново, seed 42)."""
import json

import numpy as np

from _common import out_dir, parser
from app.research_contour import engine


def main():
    ap = parser(__doc__)
    ap.add_argument('-n', type=int, default=100)
    args = ap.parse_args()
    OUT = out_dir(args.out)
    cfg = engine.make_cfg(engine.default_config_dict())
    npz = OUT / 'bpso_trace.npz'
    g = np.load(npz)['gbest_vec'] if npz.exists() else np.asarray(engine.traced_bpso(cfg)['best_vector'])
    d = engine.noise_reevals(cfg, g, args.n)
    r = dict(n=d['n'], mean=d['mean'], std=d['sd'], min=d['min'], max=d['max'],
             q05=float(np.quantile(d['values'], .05)), q95=float(np.quantile(d['values'], .95)))
    json.dump(r, open(OUT / 'noise_check.json', 'w'), indent=1)
    print(f"Повторная оценка итогового плана ({r['n']} раз): среднее {r['mean']:.2f} ± {r['std']:.2f}, "
          f"min {r['min']:.2f}, max {r['max']:.2f}")


if __name__ == '__main__':
    main()
