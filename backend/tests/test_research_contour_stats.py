"""Исследовательский контур: статистика без scipy (SPEC §10.1 T-10)."""
from __future__ import annotations

import numpy as np
import pytest

from app.research_contour import stats

# эталонные квантили t_{0,975} (scipy.stats.t.ppf, 17 знаков) — тест работает и без scipy
T975 = {1: 12.706204736174694, 2: 4.302652729749462, 5: 2.5705818356363146, 10: 2.228138851986274,
        29: 2.045229642132703, 59: 2.000995378088267}


def test_t_quantiles_table():
    for df, q in T975.items():
        assert abs(stats.t_ppf(0.975, df) - q) <= 1e-9, df


def test_t10_ci_vs_scipy():
    st = pytest.importorskip('scipy.stats')
    rng = np.random.default_rng(123)
    for k in range(5):
        n = int(rng.integers(3, 40))
        x = rng.normal(300, 30, size=n)
        d = stats.describe(x)
        lo, hi = st.t.interval(0.95, n - 1, loc=x.mean(), scale=st.sem(x))
        assert abs(d['ci95'][0] - lo) <= 1e-9 and abs(d['ci95'][1] - hi) <= 1e-9
        assert abs(d['sd'] - x.std(ddof=1)) <= 1e-12
    a, b = rng.normal(300, 20, 11), rng.normal(320, 50, 9)
    w = stats.welch_diff(a, b)
    res = st.ttest_ind(a, b, equal_var=False)
    ci = res.confidence_interval(0.95)
    assert abs(w['ci95'][0] - ci.low) <= 1e-9 and abs(w['ci95'][1] - ci.high) <= 1e-9


def test_describe_edge_cases():
    one = stats.describe([5.0])
    assert one['n'] == 1 and one['sd'] is None and one['ci95'] is None and one['mean'] == 5.0
    flat = stats.describe([470.3743011320755] * 11)
    assert flat['sd'] == 0.0 and flat['ci95'][0] == flat['ci95'][1]
    assert stats.describe([])['n'] == 0
    assert stats.welch_diff([1.0], [2.0, 3.0]) is None
    z = stats.welch_diff([1.0, 1.0], [2.0, 2.0])
    assert z['diff'] == -1.0 and z['ci95'] == [-1.0, -1.0]
