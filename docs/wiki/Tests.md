# Тесты

Тесты написаны на **pytest** и лежат в `backend/tests/`. Им не нужны ключи LLM, интернет и Docker: используется временная
SQLite-база (`test_service_desk.db`, удаляется после каждого теста), пароли демо-учёток подставляет `tests/conftest.py` (`pytest-*-pw`).

## Запуск

Требуется Python 3.12+ (см. [Установка](Installation.md)).

```bash
scripts/test.sh -q                         # все тесты
scripts/test.sh tests/test_api.py -k login # выборочно
```

Полный прогон занимает несколько минут: тесты исследовательского контура выполняют настоящие вычисления BPSO.

## Что покрыто

| Файл | Область |
|---|---|
| `test_api.py` | аутентификация, роли, заявки, комментарии, вложения, политика триажа, пользователи, экспорт |
| `test_service_contours.py` | контуры служб: выбор «Сервисной поддержки», изоляция `404`, Total operator, привязки заявителей, миграция, сортировка учёток |
| `test_agents.py` | агенты триажа, верификатор, разбор `access.dat`, SLA-риск |
| `test_knowledge.py` | RAG, поиск, цитаты, администрирование источников |
| `test_external_fetch.py` | загрузка публичных источников по allowlist |
| `test_metaplanner.py` | страницы и API MetaPlanner |
| `test_research.py`, `test_playbook_diversity.py` | синтетический корпус, сравнение режимов AI |
| `test_simulation.py` | DES, sweep, калибровка |
| `test_research_contour_engine.py` | parity `traced_bpso` и `optimize()`, эталон 298,67, лимиты, ландшафт |
| `test_research_contour_stats.py` | статистика (сверка с scipy, если он установлен) |
| `test_research_contour_api.py`, `_apply`, `_cli`, `_ui` | API контура, применение и откат, CLI, страница |
| `test_functional_correctness.py` | сквозные сценарии |
| `test_media_generator.py`, `test_lifelike.py`, `test_cyr_documents.py` | синтетические медиа и кириллические сканы |
| `test_splash.py` | заставка и портал |

## Известные пропуски

- `test_cyr_documents.py::test_render_handwritten_scan_png` проверяет шрифт с кириллицей; если подходящего шрифта нет
  (типично для минимального Linux), этот шаг **пропускается**. Укажите каталоги шрифтов в `LIFELIKE_FONT_DIRS`, чтобы он выполнялся.
- Тесты, требующие необязательных пакетов (например, scipy), пропускаются, если пакета нет.

## Результаты последнего прогона

Актуальные числа указаны в [CHANGELOG.md](../../CHANGELOG.md).

## Если тест падает

1. убедитесь, что окончания строк в `backend/app/metaplanner/optimize.py` — LF (иначе упадёт сверка sha256);
2. проверьте версию numpy (`pip show numpy`, ожидается 2.5.5);
3. запустите один тест с `-x -vv` и приложите вывод к issue.
