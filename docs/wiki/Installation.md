# Установка

## Требования

- **Python 3.12 или новее** (зависимость `numpy==2.5.5` требует Python ≥ 3.12; эталонные числа контура получены на 3.13 — см. [FAQ](FAQ.md));
- git, bash (Linux/macOS) или PowerShell (Windows);
- по желанию: Docker и Docker Compose, Tesseract (OCR), доступ к OpenAI-совместимому API.

## Быстрая установка скриптом

```bash
git clone <адрес-вашего-репозитория> service-desk-ai
cd service-desk-ai
scripts/setup.sh          # Windows: scripts\setup.ps1
scripts/dev.sh            # Windows: scripts\dev.ps1
```

Скрипт `setup`:

1. создаёт виртуальное окружение `backend/.venv` и ставит `requirements.txt` и `requirements-dev.txt`;
2. копирует `backend/.env.example` в `backend/.env` (если файла нет) и подставляет **случайные пароли** демо-учёток —
   они печатаются один раз, запомните или смените в `.env`;
3. создаёт пустой `backend/access.dat` и каталоги `data/`, `research_runs/`.

## Ручная установка

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip
cp .env.example .env                             # затем отредактируйте пароли DEMO_*_PASSWORD
.venv/bin/uvicorn app.main:app --reload
```

Откройте:

- http://127.0.0.1:8000/ — заставка, ведёт на портал;
- http://127.0.0.1:8000/ops — кабинет оператора;
- http://127.0.0.1:8000/metaplanner — MetaPlanner;
- http://127.0.0.1:8000/research-contour — исследовательский контур;
- http://127.0.0.1:8000/docs — Swagger (OpenAPI).

## Первый вход

Логины демо-учёток: `requester`, `operator`, `admin`. Пароли — из `DEMO_REQUESTER_PASSWORD`,
`DEMO_OPERATOR_PASSWORD`, `DEMO_ADMIN_PASSWORD` в `backend/.env`. Учётка создаётся при первом старте
**только если пароль задан**; уже созданные учётки не перезаписываются — чтобы сменить пароль существующей учётки,
используйте API администратора (`PATCH /api/admin/users/{id}`) или [сбросьте демо-данные](Scripts.md).

> **Важно.** Не используйте пароли из `.env.example` (`change-me-*`) на любом доступном из сети стенде.

## Данные демо

При `DEMO_SEED=true` и пустой базе создаются демо-заявки, а база знаний наполняется плейбуками из
`backend/app/knowledge/seed/`. Сбросить демо: `scripts/reset-demo.sh`.

## Необязательные компоненты

| Компонент | Зачем | Без него |
|---|---|---|
| LLM-ключ (`LLM_API_KEY`) | объяснения, диалог с БЗ, эмбеддинги | офлайн-режим, FTS-only поиск |
| Tesseract | OCR изображений | демо-заглушка при `MEDIA_DEMO_FALLBACK=true` |
| matplotlib (`requirements-research.txt`) | серверные PNG рисунков контура | PNG строятся кнопкой в браузере |
| ComfyUI, Qwen3-TTS | генерация синтетических медиа для исследований | не нужны для работы сервиса |
