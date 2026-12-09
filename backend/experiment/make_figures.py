# -*- coding: utf-8 -*-
"""Построение рисунков Ж.1–Ж.7 по результатам bpso_trace.py и pso_test.py.
Нужен необязательный extra: pip install -r requirements-research.txt (matplotlib).
Каталог данных и рисунков — тот же, что у остальных скриптов (--out)."""
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa
from _common import out_dir
from pso_test import rastrigin, LB, UB

plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 11, 'axes.grid': True, 'grid.alpha': .3})
OUT = out_dir(sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None); FIG = OUT / 'fig'; FIG.mkdir(exist_ok=True)
SHOW = [2, 5, 9, 14, 18]  # частицы, траектории которых показываются

def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, dpi=200); plt.close(fig)

# ---------- тестовая функция ----------
R = np.load(OUT / 'pso_rastrigin.npz'); RJ = json.load(open(OUT / 'pso_rastrigin.json'))
X, G = R['X'], R['G']
gx = np.linspace(LB, UB, 300); GX, GY = np.meshgrid(gx, gx)
Z = rastrigin(np.c_[GX.ravel(), GY.ravel()]).reshape(GX.shape)
fig, ax = plt.subplots(figsize=(7.2, 6))
cs = ax.contourf(GX, GY, Z, levels=30, cmap='viridis', alpha=.9); fig.colorbar(cs, ax=ax, label='f(x)')
for k in SHOW:
    ax.plot(X[:, k, 0], X[:, k, 1], '-o', ms=2.5, lw=1, color='white', alpha=.85)
    ax.plot(X[0, k, 0], X[0, k, 1], 's', color='orange', ms=6)
ax.plot(G[:, 0], G[:, 1], '-', color='red', lw=2, label='положение gbest по итерациям')
ax.plot(0, 0, '*', color='red', ms=14, label='глобальный минимум (0; 0)')
ax.plot([], [], 's', color='orange', label='начальные положения частиц')
ax.plot([], [], '-o', color='white', mec='k', label='траектории 5 частиц')
ax.set_xlabel('x₁'); ax.set_ylabel('x₂'); ax.legend(loc='lower left', fontsize=9, framealpha=.9)
ax.set_title('Траектории частиц PSO на функции Растригина (2D)')
save(fig, 'zh1_rastrigin_2d.png')

fig = plt.figure(figsize=(8, 6)); ax = fig.add_subplot(111, projection='3d')
s = slice(None, None, 3)
ax.plot_surface(GX[s, s], GY[s, s], Z[s, s], cmap='viridis', alpha=.55, linewidth=0)
for k in SHOW:
    ax.plot(X[:, k, 0], X[:, k, 1], rastrigin(X[:, k]) + 0.5, '-o', ms=2, lw=1, color='k')
ax.plot(G[:, 0], G[:, 1], rastrigin(G) + 0.5, '-', color='red', lw=2.5)
ax.set_xlabel('x₁'); ax.set_ylabel('x₂'); ax.set_zlabel('f(x)'); ax.view_init(42, -60)
ax.set_title('Ландшафт функции Растригина и траектории частиц (3D)')
save(fig, 'zh2_rastrigin_3d.png')

# ---------- BPSO модели MetaPlanner ----------
T = np.load(OUT / 'bpso_trace.npz'); J = json.load(open(OUT / 'bpso_trace.json'))
POS, CUR = T['pos'].astype(float), T['cur']  # (T+1, P, n), (T+1, P)
It, P, n = POS.shape
flat = POS.reshape(-1, n); mu = flat.mean(0)
U, S, Vt = np.linalg.svd(flat - mu, full_matrices=False)
evr = S ** 2 / np.sum(S ** 2)
Y = ((flat - mu) @ Vt[:2].T).reshape(It, P, 2)
gb = ((T['gbest_vec'].astype(float) - mu) @ Vt[:2].T)
fv = CUR.reshape(-1); yv = Y.reshape(-1, 2)
vmax = np.quantile(fv, .95)
fig, ax = plt.subplots(figsize=(7.4, 6))
sc = ax.scatter(yv[:, 0], yv[:, 1], s=14, c=np.minimum(fv, vmax), cmap='viridis', alpha=.85, label='оценённые положения частиц (цвет — F_total)')
fig.colorbar(sc, ax=ax, label='F_total (значения выше 95-го перцентиля срезаны)')
for k in SHOW:
    ax.plot(Y[:, k, 0], Y[:, k, 1], '-', lw=.8, color='0.25', alpha=.7)
    ax.plot(Y[0, k, 0], Y[0, k, 1], 's', color='orange', ms=6, mec='k')
ax.plot(Y[0, 0, 0], Y[0, 0, 1], 'D', color='cyan', ms=8, mec='k', label='стартовый жадный план')
ax.plot(Y[0, 1, 0], Y[0, 1, 1], 'D', color='magenta', ms=8, mec='k', label='стартовый консервативный план')
ax.plot(gb[0], gb[1], '*', color='red', ms=17, mec='k', label='итоговый gbest')
ax.plot([], [], '-', color='0.25', label='траектории 5 частиц')
ax.plot([], [], 's', color='orange', mec='k', label='их начальные положения')
ax.set_xlabel(f'ГК1 ({evr[0]*100:.1f} % дисперсии)'); ax.set_ylabel(f'ГК2 ({evr[1]*100:.1f} % дисперсии)')
ax.legend(loc='lower left', fontsize=8.5, framealpha=.9)
ax.set_title('BPSO MetaPlanner: траектории частиц в проекции на 2 главные компоненты')
save(fig, 'zh3_bpso_pca_2d.png')

Zs = np.load(OUT / 'landscape_slice.npy'); SJ = json.load(open(OUT / 'landscape_slice.json')); K = SJ['K']
aa = np.arange(K + 1); AA, BB = np.meshgrid(aa, aa, indexing='ij')
fig = plt.figure(figsize=(12, 5))
ax = fig.add_subplot(1, 2, 1)
cs = ax.contourf(BB, AA, Zs, levels=20, cmap='viridis'); fig.colorbar(cs, ax=ax, label='F_total')
ax.plot(0, 0, '*', color='red', ms=15, mec='k', label='план gbest (0; 0)')
ia, ib = SJ['argmin']; ax.plot(ib, ia, 'o', color='white', mec='k', ms=8, label='минимум на срезе')
ax.set_xlabel('β — число инвертированных бит по направлению D2'); ax.set_ylabel('α — по направлению D1'); ax.legend(fontsize=8.5)
ax.set_title('а) 2D-срез ландшафта около gbest')
ax = fig.add_subplot(1, 2, 2, projection='3d')
ax.plot_surface(BB, AA, Zs, cmap='viridis', alpha=.85, linewidth=0)
ax.scatter([0], [0], [Zs[0, 0]], color='red', s=90, marker='*')
ax.set_xlabel('β (D2)'); ax.set_ylabel('α (D1)'); ax.set_zlabel('F_total'); ax.view_init(30, -130)
ax.set_title('б) 3D-поверхность того же среза')
save(fig, 'zh4_bpso_landscape_slice.png')

H = J['history']; it = [h['it'] for h in H]
fig, axs = plt.subplots(1, 2, figsize=(11, 4.4))
ax = axs[0]
ax.plot(it, [h['gbest'] for h in H], '-o', ms=3, color='red', label='лучшее значение роя gbest')
ax.plot(it, [h['pbest_mean'] for h in H], '-', color='tab:blue', label='среднее pbest по частицам')
ax.plot(it, [h['cur_mean'] for h in H], '--', color='tab:gray', label='среднее текущих значений')
ax.axhline(J['reference_objective_total'], color='k', ls=':', label=f"повторная оценка gbest = {J['reference_objective_total']:.2f}")
ax.set_ylim(250, 560); ax.set_xlabel('итерация'); ax.set_ylabel('F_total'); ax.legend(fontsize=8.5); ax.set_title('а) прогон seed = 42')
ax = axs[1]
M = np.array([v['gbest'] for v in J['multi_seed'].values()])
for row in M: ax.plot(it, row, color='tab:blue', alpha=.25, lw=1)
ax.plot(it, M.mean(0), color='tab:blue', lw=2.2, label=f'среднее gbest по {len(M)} запускам')
ax.fill_between(it, M.min(0), M.max(0), color='tab:blue', alpha=.12, label='min–max')
ax.set_ylim(250, 560); ax.set_xlabel('итерация'); ax.set_ylabel('F_total'); ax.legend(fontsize=8.5)
ax.set_title('б) 11 запусков (seed = 42, 1…10)')
save(fig, 'zh5_bpso_convergence.png')

fig, ax = plt.subplots(figsize=(8.5, 4.6))
ax.plot(it, [h['hamming_pair'] for h in H], '-o', ms=3, label='средн. попарное расстояние Хэмминга / n')
ax.plot(it, [h['hamming_gbest'] for h in H], '-s', ms=3, label='средн. расстояние до gbest / n')
ax.plot(it, [h['entropy'] for h in H], '-^', ms=3, label='средняя энтропия битов, бит')
ax.set_ylim(0, 1.05); ax.set_xlabel('итерация'); ax.set_ylabel('мера разнообразия')
ax2 = ax.twinx(); ax2.plot(it, [h['vabs'] for h in H], ':', color='k', label='средн. |v| (правая ось)'); ax2.set_ylabel('|v|'); ax2.grid(False)
l1, n1 = ax.get_legend_handles_labels(); l2, n2 = ax2.get_legend_handles_labels(); ax.legend(l1 + l2, n1 + n2, fontsize=8.5, loc='lower left')
ax.set_title('BPSO MetaPlanner: разброс и разнообразие роя (diversity plot)')
save(fig, 'zh6_bpso_diversity.png')

fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
axs[0].semilogy(range(len(RJ['gbest'])), np.maximum(RJ['gbest'], 1e-6), '-o', ms=3, color='red'); axs[0].set_xlabel('итерация'); axs[0].set_ylabel('f(gbest), лог. шкала'); axs[0].set_title('а) сходимость лучшего значения')
axs[1].plot(range(len(RJ['diversity'])), RJ['diversity'], '-o', ms=3); axs[1].set_xlabel('итерация'); axs[1].set_ylabel('средн. расстояние до центра роя'); axs[1].set_title('б) разнообразие роя')
save(fig, 'zh7_rastrigin_conv_div.png')
json.dump(dict(pca_explained=[float(evr[0]), float(evr[1])], vmax_clip=float(vmax)), open(OUT / 'fig_meta.json', 'w'))
print('ok', evr[:2], vmax)
