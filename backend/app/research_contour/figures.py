"""Необязательная серверная отрисовка PNG (matplotlib из requirements-research.txt).

Основной путь получения PNG — клиентская кнопка «PNG» у графика. Если matplotlib не
установлен, API отвечает 501, CLI ``figures`` — понятным сообщением.
"""
from __future__ import annotations

import io
from pathlib import Path

from . import store

SUPPORTED = ('convergence', 'diversity', 'landscape')


def available() -> bool:
    try:
        import matplotlib  # noqa: F401
        return True
    except Exception:
        return False


def render(run_id: str, name: str) -> bytes:
    if name not in SUPPORTED:
        raise KeyError(name)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    analysis = store.read_analysis(run_id) or {}
    hist = (analysis.get('history') or {})
    strategy = 'hybrid_bpso' if 'hybrid_bpso' in hist else next(iter(hist), None)
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    if name == 'convergence' and strategy:
        h = hist[strategy]
        it = [x['iteration'] for x in h]
        ax.plot(it, [x['gbest'] for x in h], '-o', ms=3, color='#b63d3d', label='gbest')
        ax.plot(it, [x['pbest_mean'] for x in h], '-', color='#2f7ff3', label='среднее pbest')
        ax.plot(it, [x['cur_mean'] for x in h], '--', color='#5f7396', label='среднее текущих F')
        ax.set_xlabel('итерация')
        ax.set_ylabel('F_total')
    elif name == 'diversity' and strategy:
        h = hist[strategy]
        it = [x['iteration'] for x in h]
        for key, label in (('D_H', 'D_H'), ('D_g', 'D_g'), ('H', 'H, бит')):
            ax.plot(it, [x[key] for x in h], '-o', ms=3, label=label)
        ax2 = ax.twinx()
        ax2.plot(it, [x['vabs'] for x in h], ':', color='k', label='|v|')
        ax.set_xlabel('итерация')
    elif name == 'landscape' and analysis.get('landscape'):
        Z = analysis['landscape']['Z']
        cs = ax.imshow(Z, origin='lower', cmap='viridis')
        fig.colorbar(cs, ax=ax, label='F_total')
        ax.set_xlabel('β (D2)')
        ax.set_ylabel('α (D1)')
    else:
        raise store.StoreError(404, 'Для рисунка нет данных в этом прогоне.')
    ax.grid(alpha=0.3)
    if name != 'landscape':
        ax.legend()
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format='png', facecolor='white')
    plt.close(fig)
    return buf.getvalue()


def save_all(run_id: str, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in SUPPORTED:
        try:
            data = render(run_id, name)
        except store.StoreError:
            continue
        p = out_dir / f'{name}.png'
        p.write_bytes(data)
        paths.append(p)
    return paths
