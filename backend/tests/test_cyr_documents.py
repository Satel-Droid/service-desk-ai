"""OCR-correct Cyrillic document scans (local + lookslikepdf-style)."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from app.research.lifelike.providers import cyr_documents as cd


def test_build_form_text_has_cyrillic_structure():
    case = {
        'id': 'life_test_01',
        'title': 'Не работает VPN',
        'description': 'После обновления клиента нет доступа к внутренним ресурсам.',
        'period_date': '2026-03-12',
        'department': 'Бухгалтерия',
        'impacted_users': 3,
        'reporter': 'Иванова А.С.',
    }
    text = cd.build_form_text(case)
    assert 'ЗАЯВКА В IT-СЛУЖБУ' in text
    assert 'Не работает VPN' in text
    assert 'Бухгалтерия' in text
    assert 'Прошу принять заявку' in text


def test_render_printed_scan_png(tmp_path: Path):
    case = {
        'id': 'life_print_01',
        'title': 'Принтер не печатает',
        'description': 'На 3 этаже очередь на печать, картридж заменён, ошибка остаётся.',
        'period_date': '2026-03-12',
        'department': 'Склад',
        'impacted_users': 5,
        'reporter': 'Петров И.И.',
    }
    dest = tmp_path / 'printed.png'
    import random

    meta = cd.render_cyr_document_scan(case, dest, random.Random(1), style='printed', keep_clean=True)
    assert dest.exists()
    assert dest.stat().st_size > 20_000
    assert meta['provider'].startswith('cyr_doc+')
    assert 'Принтер не печатает' in meta['expected_ocr']
    img = Image.open(dest)
    assert img.size[0] >= 800
    assert (tmp_path / 'printed_clean.png').exists()


def test_render_handwritten_scan_png(tmp_path: Path):
    case = {
        'id': 'life_hand_01',
        'title': 'Нет интернета в переговорной',
        'description': 'Wi‑Fi пропадает, нужна срочная проверка точки доступа.',
        'period_date': '2026-03-12',
        'department': 'Маркетинг',
        'impacted_users': 8,
    }
    event = {
        'expected_ocr': (
            'ЗАЯВКА В IT-СЛУЖБУ\n'
            'ФИО заявителя: Сидорова М.А.\n'
            'Тема: Нет интернета в переговорной\n'
            'Описание проблемы:\n'
            'Wi‑Fi пропадает, нужна срочная проверка точки доступа.\n'
            'Прошу принять заявку в работу.'
        ),
        'scan_style': 'handwritten',
    }
    dest = tmp_path / 'hand.png'
    import random

    meta = cd.render_cyr_document_scan(
        case, dest, random.Random(2), style='handwritten', event=event, keep_clean=True
    )
    assert dest.exists()
    assert meta['kind'] == 'image_handwritten'
    assert 'Wi‑Fi' in meta['expected_ocr'] or 'Wi-Fi' in meta['expected_ocr'] or 'интернета' in meta['expected_ocr']
    assert dest.stat().st_size > 15_000
    clean = tmp_path / 'hand_clean.png'
    assert clean.exists()
    # Real Cyrillic ink (not empty / not all "?")
    assert cd.assert_no_question_mark_glyphs(clean, min_ink=400)
    # Font loader must accept Daneehand or other validated cyr font
    font, name = cd._first_font(cd.HAND_FONT_NAMES, 32, require_cyrillic=True)
    if name == 'default':
        pytest.skip('нет шрифта с кириллицей (задайте LIFELIKE_FONT_DIRS) — проверка шрифта пропущена')
    assert cd._font_renders_cyrillic(cd._resolve_font_names([name])[0] if cd._resolve_font_names([name]) else Path('x'))


def test_pipeline_prefers_local_cyr_docs(tmp_path: Path, monkeypatch):
    from app.research.lifelike import pipeline as pl

    monkeypatch.setenv('LIFELIKE_DOC_MODE', 'local')
    monkeypatch.setattr(pl, 'is_comfy_available', lambda: True)
    # if comfy were preferred wrongly, this would be called
    called = {'comfy': 0}

    def _fake_comfy(*_a, **_k):
        called['comfy'] += 1
        return {'provider': 'comfyui'}

    monkeypatch.setattr(pl, 'render_image_comfy', _fake_comfy)

    case = {
        'id': 'life_pipe_01',
        'title': 'Сбой CRM',
        'description': 'Таймауты при сохранении карточки клиента.',
        'period_date': '2026-03-12',
        'department': 'Продажи',
        'impacted_users': 12,
        'request_flow': {
            'events': [
                {
                    'seq': 1,
                    'kind': 'image',
                    'scan_style': 'printed',
                    'expected_ocr': 'ЗАЯВКА В IT-СЛУЖБУ\nТема: Сбой CRM\nОписание проблемы:\nТаймауты.',
                }
            ],
            'persona': {'name': 'Козлов П.П.', 'short': 'Козлов', 'phone': '+7'},
        },
    }
    import random

    files = pl.materialize_flow_media(
        case, tmp_path / 'media', random.Random(3), bundle_root=tmp_path, prefer_comfy=True
    )
    assert len(files) == 1
    assert called['comfy'] == 0
    assert files[0]['provider'].startswith('cyr_doc+')
    out = tmp_path / files[0]['path']
    assert out.exists(), files[0]
    assert out.stat().st_size > 10_000
