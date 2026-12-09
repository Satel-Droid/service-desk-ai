from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
TEST_DB = ROOT / 'test_service_desk.db'

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ['DATABASE_URL'] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ['DEMO_SEED'] = 'false'
# Пароли демо-учёток только для тестов (в коде приложения паролей нет).
# Можно переопределить через окружение перед запуском pytest.
os.environ.setdefault('DEMO_REQUESTER_PASSWORD', 'pytest-requester-pw')
os.environ.setdefault('DEMO_OPERATOR_PASSWORD', 'pytest-operator-pw')
os.environ.setdefault('DEMO_ADMIN_PASSWORD', 'pytest-admin-pw')


@pytest.fixture(autouse=True)
def reset_db():
    if TEST_DB.exists():
        TEST_DB.unlink()

    uploads_dir = ROOT / 'data' / 'uploads'
    research_dir = ROOT / 'research_runs'
    if uploads_dir.exists():
        shutil.rmtree(uploads_dir)
    if research_dir.exists():
        shutil.rmtree(research_dir)

    from app.db import init_db

    init_db()
    yield

    if TEST_DB.exists():
        TEST_DB.unlink()
    if uploads_dir.exists():
        shutil.rmtree(uploads_dir)
    if research_dir.exists():
        shutil.rmtree(research_dir)
