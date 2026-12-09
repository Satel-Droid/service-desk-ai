"""Описательная статистика без scipy: mean/sd/SEM/медиана/IQR/ДИ Стьюдента, Уэлч.

Квантиль t-распределения вычисляется численно: функция распределения через
регуляризованную неполную бета-функцию (цепная дробь Лентца) и обращение
бисекцией. Точность ~1e-13, что заведомо лучше требуемых 1e-9 (тест T-10
сверяет со ``scipy.stats.t``, scipy в тестах — только dev-зависимость).
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

_EPS = 1e-16
_TINY = 1e-300


def _betacf(a: float, b: float, x: float) -> float:
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < _TINY:
        d = _TINY
    d = 1.0 / d
    h = d
    for m in range(1, 5000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < _TINY:
            d = _TINY
        c = 1.0 + aa / c
        if abs(c) < _TINY:
            c = _TINY
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < _TINY:
            d = _TINY
        c = 1.0 + aa / c
        if abs(c) < _TINY:
            c = _TINY
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < _EPS:
            break
    return h


def betainc_reg(a: float, b: float, x: float) -> float:
    """Регуляризованная неполная бета-функция I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_bt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    bt = math.exp(ln_bt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_cdf(t: float, df: float) -> float:
    if math.isinf(df):
        return 0.5 * math.erfc(-t / math.sqrt(2.0))
    x = df / (df + t * t)
    tail = 0.5 * betainc_reg(df / 2.0, 0.5, x)
    return 1.0 - tail if t >= 0 else tail


def _norm_ppf(p: float) -> float:
    lo, hi = -40.0, 40.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def t_ppf(p: float, df: float) -> float:
    """Квантиль распределения Стьюдента (p ∈ (0, 1), df > 0, допускается дробное)."""
    if not 0.0 < p < 1.0:
        raise ValueError('p must be in (0, 1)')
    if math.isinf(df) or df > 1e7:
        return _norm_ppf(p)
    if p < 0.5:
        return -t_ppf(1.0 - p, df)
    lo, hi = 0.0, 1.0
    while t_cdf(hi, df) < p:
        hi *= 2.0
        if hi > 1e12:
            break
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-15 * max(1.0, hi):
            break
    return 0.5 * (lo + hi)


def _clean(values: Iterable[float]) -> np.ndarray:
    return np.asarray([float(v) for v in values if v is not None and not math.isnan(float(v))], dtype=float)


def describe(values: Sequence[float], *, zero_tol: float = 1e-9) -> dict:
    """n, mean, sd (ddof=1), SEM, ДИ95 Стьюдента, медиана, Q1–Q3, min–max.

    Для n < 2 разброс и ДИ — ``None`` (в UI выводится «—»). sd < zero_tol
    выводится как 0 (детерминированные планы greedy/conservative).
    """
    arr = _clean(values)
    n = int(arr.size)
    if n == 0:
        return {'n': 0, 'mean': None, 'sd': None, 'sem': None, 'ci95': None, 'median': None,
                'q1': None, 'q3': None, 'min': None, 'max': None}
    mean = float(arr.mean())
    out = {
        'n': n,
        'mean': mean,
        'median': float(np.median(arr)),
        'q1': float(np.quantile(arr, 0.25)),
        'q3': float(np.quantile(arr, 0.75)),
        'min': float(arr.min()),
        'max': float(arr.max()),
    }
    if n < 2:
        out.update(sd=None, sem=None, ci95=None)
        return out
    sd = float(arr.std(ddof=1))
    if sd < zero_tol:
        sd = 0.0
    sem = sd / math.sqrt(n)
    q = t_ppf(0.975, n - 1)
    out.update(sd=sd, sem=sem, ci95=[mean - q * sem, mean + q * sem], t_quantile=q)
    return out


def welch_diff(a: Sequence[float], b: Sequence[float]) -> dict | None:
    """Разность средних a − b и 95 % ДИ Уэлча (выборки непарные)."""
    xa, xb = _clean(a), _clean(b)
    if xa.size < 2 or xb.size < 2:
        return None
    ma, mb = float(xa.mean()), float(xb.mean())
    va, vb = float(xa.var(ddof=1)), float(xb.var(ddof=1))
    na, nb = xa.size, xb.size
    se2 = va / na + vb / nb
    diff = ma - mb
    if se2 <= 1e-18:
        return {'diff': diff, 'ci95': [diff, diff], 'df': None, 'se': 0.0}
    se = math.sqrt(se2)
    denom = (va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1)
    df = se2 ** 2 / denom if denom > 0 else float('inf')
    q = t_ppf(0.975, df)
    return {'diff': diff, 'ci95': [diff - q * se, diff + q * se], 'df': df, 'se': se}
