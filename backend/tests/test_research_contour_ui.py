"""Исследовательский контур: формулировки UI (решение руководителя: без утверждений о превосходстве ЛП)
и явная пометка упрощённой политики hybrid_bpso в DES."""
from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.research_contour import api as rc_api
from app.research_contour import engine

client = TestClient(app)
STATIC = Path(__file__).resolve().parents[1] / 'app' / 'static' / 'research_contour'
UI_FILES = [STATIC / 'index.html', STATIC / 'assets' / 'app.js', STATIC / 'assets' / 'styles.css']

# корни слов, которых в интерфейсе быть не должно (сравнение стратегий подаётся нейтрально)
FORBIDDEN = [
    re.compile(r'превосход', re.I),
    re.compile(r'(?<![а-яё])лучше(?![а-яё])', re.I),
    re.compile(r'значим', re.I),
    re.compile(r'эффективнее', re.I),
    re.compile(r'выигрыш', re.I),
]


def _ui_texts() -> dict[str, str]:
    texts = {p.name: p.read_text(encoding='utf-8') for p in UI_FILES}
    texts['DES_NOTE'] = rc_api.DES_NOTE
    texts['STRATEGIES'] = repr(engine.STRATEGIES)
    texts['METRIC_LABELS'] = repr(getattr(engine, 'METRIC_LABELS', ''))
    return texts


def test_no_superiority_wording():
    hits = []
    for name, text in _ui_texts().items():
        for rx in FORBIDDEN:
            for m in rx.finditer(text):
                hits.append(f'{name}: «{text[max(0, m.start() - 30): m.end() + 30]}»')
    assert not hits, 'Недопустимые формулировки:\n' + '\n'.join(hits)


def test_des_policy_labelled_simplified():
    html = (STATIC / 'index.html').read_text(encoding='utf-8')
    for text in (html, rc_api.DES_NOTE):
        assert 'упрощённая модель' in text
        assert '0,9' in text
    page = client.get('/research-contour')
    assert page.status_code == 200 and 'упрощённая модель' in page.text


def test_both_bpso_variants_shown_with_spread():
    js = (STATIC / 'assets' / 'app.js').read_text(encoding='utf-8')
    # таблица статистики показывает среднее ± sd для gbest и отчётного F у каждой выбранной стратегии
    assert 'gbest: среднее ± sd' in js and 'отчётное F: среднее ± sd' in js
    assert "'bpso_pure'" in js and "'hybrid_bpso'" in js and "'random_search'" in js


def test_how_to_read_gbest_bias_and_pairs():
    js = (STATIC / 'assets' / 'app.js').read_text(encoding='utf-8')
    assert 'gbest</strong> — минимум по зашумлённым оценкам' in js and 'смещён вниз' in js
    assert 'основная пара' in js and 'бюджет НЕ равен' in js
    assert 'bpso_pure_eq' in js

def test_d6_d7_estimate_bound_and_table_wrap():
    js = (STATIC / 'assets' / 'app.js').read_text(encoding='utf-8')
    css = (STATIC / 'assets' / 'styles.css').read_text(encoding='utf-8')
    assert 'local_search_steps * 0.1' in js and 'Верхняя граница вычислений F' in js
    assert 'est.bound > max' in js
    assert '#journal-table td, #applied-table td { white-space: normal; }' in css

def test_table13_caption_and_table12_alias():
    """Подпись в UI — таблица 13; идентификаторы API/режима table12 сохранены как алиас."""
    html = (STATIC / 'index.html').read_text(encoding='utf-8')
    js = (STATIC / 'assets' / 'app.js').read_text(encoding='utf-8')
    assert 'Воспроизвести таблицу 13' in html and 'табл. 13' in html
    assert 'Воспроизвести таблицу 12' not in html and 'табл. 12' not in html and 'Таблица 12' not in js
    assert "mode: 'table12'" in js or "mode: 'table12'" in html or "startRun({ mode: 'table12' })" in js
    assert 'id="btn-table12"' in html
    assert 'const DEFAULT_MAX_EVALS = 300000' in js
