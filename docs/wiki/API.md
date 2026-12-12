# API

REST API на FastAPI. Интерактивная документация (Swagger UI) — `/docs`, схема — `/openapi.json`.

## Аутентификация

1. `POST /api/auth/login` с телом `{"username": "operator", "password": "<значение DEMO_OPERATOR_PASSWORD>"}` → `{"token": "...", "user": {...}}`.
2. Дальше передавайте заголовок `Authorization: Bearer <token>`.
3. Для `<img>`/`<audio>` допускается query-параметр `?access_token=<token>` (на эндпоинтах вложений и медиа).
4. Токен живёт `SESSION_TTL_HOURS` часов; `POST /api/auth/logout` его отзывает.

Ошибки: `401` — нет/просрочен токен, `403` — роль не подходит, `422` — неверное тело запроса.

## Пример

```bash
BASE=http://127.0.0.1:8000
TOKEN=$(curl -s $BASE/api/auth/login -H 'Content-Type: application/json' \
  -d "{\"username\":\"operator\",\"password\":\"$DEMO_OPERATOR_PASSWORD\"}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s $BASE/api/tickets -H "Authorization: Bearer $TOKEN"
curl -s -X POST $BASE/api/tickets/1/analyze -H "Authorization: Bearer $TOKEN"
```

## Эндпоинты основного приложения

| Метод | Путь | Кто может | Назначение |
|---|---|---|---|
| `GET` | `/` | без входа | заставка (кнопка «Sign in» ведёт на /portal) |
| `GET` | `/splash` | без входа | та же заставка |
| `GET` | `/ops` | без входа | кабинет оператора |
| `GET` | `/portal` | без входа | портал заявителя |
| `GET` | `/metaplanner` | без входа | консоль MetaPlanner |
| `GET` | `/metaplanner/plan-designer` | без входа | конструктор плана |
| `GET` | `/metaplanner/scenario-lab` | без входа | лаборатория сценариев |
| `GET` | `/health` | без входа | процесс жив |
| `GET` | `/ready` | без входа | готовность, статус LLM/RAG |
| `GET` | `/api/metaplanner/config` | operator, admin | сценарный конфиг планировщика |
| `GET` | `/api/metaplanner/latest` | operator, admin | последний план (или расчёт при первом обращении) |
| `POST` | `/api/metaplanner/run` | operator, admin | запустить BPSO-оптимизацию |
| `GET` | `/api/knowledge/search` | operator, admin | поиск по базе знаний |
| `GET` | `/api/knowledge/status` | operator, admin | покрытие эмбеддингами, режим grounding |
| `GET` | `/api/knowledge/external/status` | operator, admin | состояние внешней загрузки |
| `POST` | `/api/knowledge/reindex` | operator, admin | докачать эмбеддинги |
| `GET` | `/api/admin/knowledge/sources` | operator, admin | источники знаний |
| `GET` | `/api/admin/knowledge/categories` | operator, admin | категории |
| `GET` | `/api/admin/knowledge/documents` | operator, admin | документы |
| `POST` | `/api/admin/knowledge/sources` | operator, admin | создать/обновить источник |
| `POST` | `/api/admin/knowledge/ingest/url` | operator, admin | загрузить документ по URL (allowlist) |
| `POST` | `/api/admin/knowledge/ingest/upload` | operator, admin | загрузить файл |
| `POST` | `/api/admin/knowledge/sources/{source_id}/sync` | operator, admin | синхронизировать источник |
| `POST` | `/api/admin/knowledge/dialog` | operator, admin | диалог с базой знаний с цитатами |
| `POST` | `/api/auth/login` | без входа | вход: {username, password} → {token, user} |
| `GET` | `/api/auth/me` | любой вошедший | текущий пользователь |
| `POST` | `/api/auth/logout` | любой вошедший | выход |
| `GET` | `/api/tickets` | любой вошедший | список заявок с фильтрами |
| `GET` | `/api/service-operators` | любой вошедший | варианты списка «Сервисная поддержка» для формы новой заявки |
| `POST` | `/api/tickets` | любой вошедший | создать заявку (поле `service_operator_id` — контур) |
| `POST` | `/api/tickets/preview` | operator, admin | предпросмотр AI по черновику |
| `GET` | `/api/tickets/{ticket_id}` | любой вошедший | карточка заявки |
| `GET` | `/api/tickets/{ticket_id}/knowledge` | operator, admin | контекст из БЗ |
| `GET` | `/api/tickets/{ticket_id}/similar` | operator, admin | похожие заявки |
| `POST` | `/api/tickets/{ticket_id}/analyze` | operator, admin | AI-анализ заявки |
| `POST` | `/api/tickets/{ticket_id}/ai-suggest` | operator, admin | повторная AI-подсказка |
| `POST` | `/api/tickets/{ticket_id}/decision` | operator, admin | решение оператора по AI-подсказке |
| `POST` | `/api/tickets/{ticket_id}/status` | operator, admin | смена статуса |
| `POST` | `/api/tickets/{ticket_id}/comments` | любой вошедший | комментарий |
| `GET` | `/api/tickets/{ticket_id}/attachments` | любой вошедший | список вложений |
| `POST` | `/api/tickets/{ticket_id}/attachments` | любой вошедший | загрузить вложение (до 10 МБ) |
| `GET` | `/api/attachments/{attachment_id}` | любой вошедший | скачать вложение |
| `GET` | `/api/settings/triage-policy` | operator, admin | политика триажа |
| `GET` | `/api/settings/triage-policy/history` | operator, admin | история ревизий |
| `PUT` | `/api/settings/triage-policy` | admin | изменить политику |
| `POST` | `/api/settings/triage-policy/rollback/{revision_id}` | admin | откатить ревизию |
| `GET` | `/api/research/latest` | operator, admin | последний прогон сравнения режимов AI |
| `POST` | `/api/research/run` | operator, admin | запустить прогон |
| `GET` | `/api/research/dataset` | operator, admin | синтетический датасет |
| `GET` | `/api/research/dataset/manifest` | operator, admin | манифест датасета |
| `POST` | `/api/research/dataset/regenerate` | admin | перегенерировать датасет |
| `POST` | `/api/research/artifacts/build` | admin | собрать bundle результатов |
| `POST` | `/api/research/synthetic-live/build` | admin | собрать синтетические медиа |
| `POST` | `/api/research/lifelike/build` | admin | собрать «живой» корпус (OCR/TTS/ComfyUI) |
| `GET` | `/api/research/synthetic-live` | operator, admin | список синтетических кейсов |
| `GET` | `/api/research/synthetic-live/media/{media_path:path}` | operator, admin | медиафайл кейса |
| `POST` | `/api/simulation/calibrate` | operator, admin | калибровка DES |
| `POST` | `/api/simulation/run` | operator, admin | прогон DES |
| `POST` | `/api/simulation/sweep` | operator, admin | параметрический sweep |
| `GET` | `/api/simulation/latest` | operator, admin | последний результат |
| `GET` | `/api/export/simulation/latest` | operator, admin | экспорт имитации |
| `GET` | `/api/export/tickets` | operator, admin | экспорт заявок (JSON/CSV) |
| `GET` | `/api/export/research/latest` | operator, admin | экспорт исследовательского прогона |
| `POST` | `/api/tickets/{ticket_id}/attachments/{attachment_id}/convert` | operator, admin | OCR/голос → поля заявки |
| `POST` | `/api/tickets/{ticket_id}/apply-fields` | operator, admin | применить поля к заявке и пересчитать AI |
| `GET` | `/api/dashboard/queue` | operator, admin | очередь для дашборда |
| `GET` | `/api/dashboard/stats` | operator, admin | статистика дашборда |
| `GET` | `/api/stats` | operator, admin | агрегированная статистика |
| `GET` | `/api/admin/users` | admin | список пользователей; сортировка `?sort=username\|full_name\|role\|created_at&order=asc\|desc` |
| `POST` | `/api/admin/users` | admin | создать пользователя |
| `PATCH` | `/api/admin/users/{user_id}` | admin | изменить пользователя (в т.ч. пароль, `is_total_operator`, `operator_ids`) |
| `PUT` | `/api/admin/users/{user_id}/operators` | admin | привязать заявителя к операторам служб: `{"operator_ids": [..]}` |
| `DELETE` | `/api/admin/users/{user_id}` | admin | удалить пользователя |

Заметки: заявитель (`requester`) видит только свои заявки; обычный оператор — только заявки своего контура;
`Total operator` и `admin` — все заявки (см. ниже).
Допустимые типы вложений и лимит размера заданы в `app/main.py` (`ALLOWED_ATTACHMENT_SUFFIXES`, `MAX_ATTACHMENT_BYTES`).

## Контуры сервисных служб

Каждая служба (хозяйственная, электро-, сантехслужба и т. п.) — это учётка с ролью `operator`. Заявка относится к
контуру той службы, которую заявитель выбрал в списке **«Сервисная поддержка»** (`tickets.service_operator_id`).

| Кто | Что видит |
|---|---|
| `requester` | только свои заявки; в списке «Сервисная поддержка» — назначенные администратором службы, а без привязок — все обычные операторы |
| `operator` | только заявки своего контура; чужая заявка в любой ручке отвечает `404`, как несуществующая |
| `operator` с `is_total_operator = true` («Total operator») | заявки всех контуров и заявки без контура; в список выбора службы не попадает |
| `admin` | всё; управляет флагом `is_total_operator` и привязками заявителей |

Проверки при создании заявки: без выбранной службы — `422`, служба вне привязок заявителя — `403`.
`admin` и `Total operator` могут создать заявку в «Общую очередь» (без контура).

Привязки заявителей хранятся в таблице `requester_operator_bindings`:

```http
PUT /api/admin/users/42/operators
Authorization: Bearer <token>
Content-Type: application/json

{"operator_ids": [5, 7]}
```

Пустой список снимает привязки.

## Исследовательский контур (`/api/research-contour`)

Роли: просмотр и запуск — operator/admin; применение, откат, удаление — только admin.

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/research-contour` | страница контура |
| GET | `/api/research-contour/meta` | пределы параметров, окружение, версии |
| GET | `/api/research-contour/workload` | пресет нагрузки «глава 4» |
| POST | `/api/research-contour/runs` | поставить прогон в очередь (HTTP 202) |
| GET | `/api/research-contour/runs` | журнал прогонов |
| GET | `/api/research-contour/runs/{run_id}` | запись о прогоне, статус и итоги |
| GET | `…/runs/{run_id}/frames` | кадры по итерациям (для анимации) |
| GET | `…/runs/{run_id}/analysis` | история, PCA, срез ландшафта, Растригин |
| POST | `…/runs/{run_id}/cancel` | отменить |
| GET / POST | `…/runs/{run_id}/export`, `…/export/zip` | экспорт JSON/CSV/ZIP |
| GET | `…/runs/{run_id}/figure/{name}.png` | серверный PNG (нужен matplotlib, иначе 501) |
| POST | `…/landscape` | пересчёт среза ландшафта |
| GET | `…/table12` | эталонная таблица сравнения стратегий |
| GET / POST | `…/runs/{run_id}/apply-preview`, `…/apply` | предпросмотр и применение плана (admin) |
| GET | `…/applied` | история применений |
| POST | `…/applied/{backup_id}/rollback` | откат применения (admin) |
| DELETE | `…/runs/{run_id}` | удалить прогон (admin) |

Подробности — [Исследовательский контур и BPSO](Research-Contour-and-BPSO.md).
