# Proactive Service Desk AI

Исследовательский прототип сервис-деска с **AI-триажем заявок**, **базой знаний (RAG)** и **менеджерским планировщиком обращений (смен) на основе бинарного роя частиц (BPSO)**.
Разработан в рамках магистерской выпускной квалификационной работы; документация — на русском языке.

> ⚠️ **Это учебный проект, а не коммерческий промышленный продукт.** Демо-учётки создаются из паролей, которые задаются вручную в `.env`
> (в коде паролей нет). Перед выставлением в интернет прочитайте [SECURITY.md](SECURITY.md).

## Возможности

- **Контуры сервисных служб**: заявитель выбирает «Сервисную поддержку» (учётку оператора службы) в форме новой заявки; обычный оператор видит только заявки своего контура, `Total operator` и `admin` — все; администратор привязывает заявителей к службам и сортирует таблицу учёток (см. [вики → API](docs/wiki/API.md#контуры-сервисных-служб)).
- Кабинет оператора: очередь, AI-анализ (категория, приоритет, группа, уверенность, объяснение с цитатами), решение оператора, SLA-риск.
- Многоагентный контур intake → triage → routing → verifier → LLM; **без ключа LLM работает офлайн**.
- База знаний: SQLite FTS5 + переранжирование эмбеддингами, цитаты, загрузка документов.
- Вложения: текст из PDF/DOCX/XLSX, OCR изображений и голос → шаблон заявки.
- **MetaPlanner**: BPSO-оптимизация плана смены (ресурсы × слоты × классы заявок × AI-режимы) с учётом риска (CVaR).
- **Исследовательский контур** (`/research-contour`): воспроизводимый эксперимент BPSO со статистикой по seed.
- Simulation Lab (DES) и синтетический исследовательский корпус.

## Быстрый старт

```bash
git clone <адрес-репозитория> service-desk-ai && cd service-desk-ai
scripts/setup.sh          # Windows: scripts\setup.ps1  (создаст backend/.env со случайными паролями)
scripts/dev.sh            # Windows: scripts\dev.ps1
```

Откройте http://127.0.0.1:8000/ (Swagger — `/docs`). Логины демо-учёток: `requester`, `operator`, `admin`; **пароли** — в `backend/.env`
(`DEMO_REQUESTER_PASSWORD`, `DEMO_OPERATOR_PASSWORD`, `DEMO_ADMIN_PASSWORD`).

### Docker

```bash
scripts/docker.sh up
scripts/docker.sh verify     # F_total=298.67 — контрольная проверка BPSO
```

## Демо-аккаунты — важно

В репозитории **нет** зашитых паролей. Учётка создаётся при первом старте, только если задан соответствующий `DEMO_*_PASSWORD`.
Значения `change-me-*` из `.env.example` — заглушки: **обязательно замените** их (или используйте `scripts/setup`, который сгенерирует случайные).

## Документация

Вики в [docs/wiki/](docs/wiki/Home.md): [обзор](docs/wiki/Overview.md) · [архитектура](docs/wiki/Architecture.md) ·
[установка](docs/wiki/Installation.md) · [конфигурация](docs/wiki/Configuration.md) · [развёртывание](docs/wiki/Deploy.md) ·
[API](docs/wiki/API.md) · [BPSO и исследовательский контур](docs/wiki/Research-Contour-and-BPSO.md) · [скрипты](docs/wiki/Scripts.md) ·
[тесты](docs/wiki/Tests.md) · [FAQ](docs/wiki/FAQ.md) · [участие](docs/wiki/Contributing.md).

## Структура репозитория

```
backend/            приложение FastAPI (app/), тесты (tests/), скрипты исследований (experiment/), Dockerfile, docker-compose.yml
  app/metaplanner/    ядро планировщика и BPSO
  app/research_contour/ воспроизводимый эксперимент BPSO
  app/agents/ app/knowledge/ app/simulation/ app/research/
deploy/             пример nginx, скрипты контура
docs/               вики (docs/wiki) и материалы исследовательского контура
scripts/            скрипты управления (bash + PowerShell)
```

## Лицензия

MIT (см. [LICENSE](LICENSE)).
