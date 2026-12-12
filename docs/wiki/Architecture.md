# Архитектура

## Общая схема

```mermaid
flowchart LR
  subgraph Client["Браузер"]
    S["Заставка /"]
    P["Портал /portal"]
    O["Кабинет оператора /ops"]
    M["MetaPlanner /metaplanner"]
    RC["Исследовательский контур /research-contour"]
  end

  subgraph API["FastAPI (backend/app)"]
    MAIN["main.py — HTTP-слой, роли"]
    AUTH["auth.py — токены сессий"]
    REPO["repository.py — SQL"]
    AG["agents/ — AI-триаж"]
    KN["knowledge/ — RAG"]
    MP["metaplanner/ + metaplanner_service.py — BPSO"]
    SIM["simulation/ — DES"]
    RES["research/ — корпус и сравнение режимов"]
    RCM["research_contour/ — эксперимент BPSO"]
  end

  DB[("SQLite: data/service_desk.db")]
  FILES[("data/ и research_runs/ — загрузки, журнал прогонов")]
  LLM{{"OpenAI-совместимый LLM API (необязательно)"}}
  WEB{{"Публичные правовые ресурсы (allowlist)"}}

  S --> MAIN
  P --> MAIN
  O --> MAIN
  M --> MAIN
  RC --> RCM
  MAIN --> AUTH
  MAIN --> REPO --> DB
  MAIN --> AG --> LLM
  AG --> KN --> DB
  KN --> LLM
  KN --> WEB
  MAIN --> MP
  MAIN --> SIM
  MAIN --> RES
  RCM --> MP
  RCM --> FILES
  MAIN --> FILES
```

## Поток обработки заявки

```mermaid
sequenceDiagram
  participant U as Заявитель
  participant A as API
  participant AG as Агенты
  participant K as База знаний
  participant L as LLM
  participant OP as Оператор
  U->>A: POST /api/tickets
  OP->>A: POST /api/tickets/{id}/analyze
  A->>K: контекст и цитаты (FTS5 + эмбеддинги)
  A->>AG: intake → triage → routing → verifier
  AG->>L: объяснение и следующий шаг (если есть ключ)
  L-->>AG: ответ или fallback без LLM
  AG-->>A: категория, приоритет, группа, уверенность, needs_human_review
  A-->>OP: AI-подсказка с цитатами
  OP->>A: POST /api/tickets/{id}/decision
```

### Агенты

| Агент | Файл | Задача |
|---|---|---|
| intake | `agents/intake_agent.py` | нормализация текста, исправление опечаток, сигналы (сеть, доступ, ИБ…) |
| triage | `agents/triage_agent.py` | категория, приоритет, уверенность, объяснение |
| routing | `agents/routing_agent.py` | группа исполнителей |
| verifier | `agents/verifier_agent.py` | нужна ли проверка человеком (политика: порог уверенности, мало данных, обязательные категории) |
| LLM | `agents/llm_client.py` | обогащение, диалог с базой знаний, эмбеддинги; при ошибке — детерминированный fallback |
| SLA | `agents/sla_risk.py` | риск нарушения SLA и next best action |

## Модули backend/app

| Модуль | Назначение |
|---|---|
| `main.py` | HTTP-слой, роутинг, статика, права доступа |
| `config.py` | настройки из окружения |
| `db.py` | схема SQLite и мягкие миграции |
| `repository.py` | запросы к БД, пароли (PBKDF2-SHA256), сессии |
| `policy.py` | политика триажа |
| `attachment_extractor.py` | текст из вложений, OCR/STT по кнопке |
| `knowledge/` | реестр знаний, чанки, поиск, внешние источники |
| `metaplanner/` | ядро планировщика: кодирование, оценка, BPSO |
| `metaplanner_service.py` | запуск и подготовка ответа для UI |
| `research/` | синтетический корпус, сравнение режимов AI |
| `simulation/` | DES, калибровка, sweep |
| `research_contour/` | воспроизводимый эксперимент BPSO (API, очередь, журнал) |
| `static/` | фронтенд без сборки |

## Схема данных (SQLite)

Таблицы: `users`, `sessions`, `tickets`, `ai_suggestions`, `ticket_events`, `comments`, `ticket_attachments`,
`triage_policy_settings`, `triage_policy_history`, `requester_operator_bindings`, `schema_migrations`, а также реестр знаний: `knowledge_sources`, `knowledge_categories`,
`knowledge_ingestion_runs`, `knowledge_documents`, `knowledge_chunks`, `knowledge_document_links`.
Поддерживается только `sqlite:///` (см. `config.resolve_sqlite_path`).

### Контуры сервисных служб

- `tickets.service_operator_id` — контур заявки (учётка «Оператор» выбранной сервисной поддержки);
- `users.is_total_operator` — «Total operator», видит все контуры;
- `requester_operator_bindings(requester_id, operator_id)` — какие службы доступны заявителю.

Миграция `db._migrate_service_contours` добавляет колонки и таблицу «на лету», а флаг Total operator для учётки
`operator` ставит один раз (ключ `service_contours_v1` в `schema_migrations`). Фильтр видимости собран в
`repository.py` (параметр `viewer` у выборок заявок, статистики и очереди) и применяется всеми ручками `main.py`
и `metaplanner_service.py`, поэтому чужая заявка недоступна ни на доске, ни через API (`404`).

## Принципы

- **Деградация без LLM**: все AI-функции имеют детерминированный fallback.
- **Воспроизводимость**: расчёты BPSO детерминированы при фиксированном seed и версии numpy.
- **Безопасность по умолчанию**: секреты только из окружения, демо-пароли не хранятся в коде.
