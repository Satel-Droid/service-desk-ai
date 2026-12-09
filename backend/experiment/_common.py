# -*- coding: utf-8 -*-
"""Общее для скриптов Приложения Ж: путь к backend/ и каталог вывода.

Скрипты — тонкие обёртки над app/research_contour/engine.py (тот же модуль расчёта,
что в API/UI/CLI), поэтому числа совпадают с исследовательским контуром.
Вывод по умолчанию — в RC_DATA_DIR/experiment_out (или backend/data/research_contour/experiment_out),
чтобы не засорять отслеживаемые git-файлы; переопределяется аргументом --out.
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent  # каталог backend/
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))


def out_dir(arg=None) -> Path:
    if arg:
        p = Path(arg)
    elif os.getenv('RC_DATA_DIR'):
        p = Path(os.getenv('RC_DATA_DIR')) / 'experiment_out'
    else:
        p = BASE / 'data' / 'research_contour' / 'experiment_out'
    p.mkdir(parents=True, exist_ok=True)
    return p


def parser(desc: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument('--out', help='каталог вывода')
    return ap
