# -*- coding: utf-8 -*-
"""Срез ландшафта F_total около найденного плана gbest (обёртка над engine.landscape).
Направления D1, D2 — две непересекающиеся группы по K бит (перестановка с seed = 0);
каждая точка оценивается с фиксированным ГСЧ (seed = 42)."""
import json

import numpy as np

from _common import out_dir, parser
from app.research_contour import engine


def main():
    ap = parser(__doc__)
    ap.add_argument('-K', type=int, default=20)
    ap.add_argument('--direction-seed', type=int, default=0)
    args = ap.parse_args()
    OUT = out_dir(args.out)
    cfg = engine.make_cfg(engine.default_config_dict())
    npz = OUT / 'bpso_trace.npz'
    g = np.load(npz)['gbest_vec'] if npz.exists() else np.asarray(engine.traced_bpso(cfg)['best_vector'])
    land = engine.landscape(cfg, g, K=args.K, direction_seed=args.direction_seed)
    Z = np.asarray(land['Z'])
    np.save(OUT / 'landscape_slice.npy', Z)
    json.dump(dict(K=land['K'], D1=land['D1'], D2=land['D2'], z00=land['z00'], zmin=land['zmin'], zmax=land['zmax'],
                   argmin=land['argmin']), open(OUT / 'landscape_slice.json', 'w'), indent=1)
    print(land['z00'], land['zmin'], land['zmax'], tuple(land['argmin']))


if __name__ == '__main__':
    main()
