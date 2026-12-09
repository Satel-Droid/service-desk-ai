# Исследовательский контур MetaPlanner — развёртывание

Новых системных пакетов и pip-зависимостей нет; `Dockerfile` не меняется (код контура лежит внутри `backend/app/`).
Единственная правка зависимостей — фиксация `numpy==2.5.5` в `backend/requirements.txt` (поток ГСЧ numpy
определяет число 298,67; см. «Если число не 298,67»).

## Команды до зелёного verify (Docker)

```bash
cd deploy/research_contour
./up.sh            # build + up -d + ожидание /ready + verify.sh
./verify.sh        # повторная проверка в любой момент
./down.sh          # остановить (данные в backend/data сохраняются)
```

Ожидаемый вывод `verify.sh`:

```
OK  F_total=298.67  greedy=470.37  conservative=2096.19  (λ=0.40)
python 3.12.x · numpy 2.5.5 · время … с · rc 1.0.0
```

Код выхода: 0 — совпадает, 1 — не совпадает (выводится причина), 2 — нет Docker.

`up.sh` идемпотентен: создаёт `backend/.env` из `.env.example` и пустой `backend/access.dat` **только если их нет**
(содержимое существующих файлов не читается), каталоги `data/` и `research_runs/`. `DOMAIN` и `PROXY_PORT` берутся
из окружения; по умолчанию пустые — тогда порт задаёт `docker-compose.yml` (`127.0.0.1:18081`).

## Без Docker

```bash
cd backend
python -m venv .venv && .venv/bin/pip install -r requirements.txt
DEMO_SEED=true .venv/bin/uvicorn app.main:app            # http://127.0.0.1:8000/research-contour
../deploy/research_contour/verify.sh --local             # или: .venv/bin/python -m app.research_contour.cli verify
```

## Переменные (все необязательны)

| Переменная | По умолчанию | Смысл |
|---|---|---|
| `RC_DATA_DIR` | `<каталог БД>/research_contour` (в Docker — `/app/data/research_contour`, внутри тома) | журнал прогонов, резервные копии применений |
| `RC_MAX_WORKERS` | 1 | одновременно считаемых заданий |
| `RC_MAX_EVALS` | 300000 | лимит верхней границы числа вычислений F на прогон (P·(1+T·(1+ls)) для гибрида и стратегий с его бюджетом; оценка 0,1 — только для показа времени). 300 000 достаточно для полного набора 11 seed × 6 стратегий (граница 263 765). Переопределяется этой переменной окружения. |
| `RC_JOB_TIMEOUT_S` | 900 | таймаут задания |
| `RC_MAX_RUNS` | 200 | порог предупреждения в журнале |

Пример — `docker-compose.override.example.yml`.

Обратный прокси: в nginx для этого location нужен `proxy_read_timeout 120s` (опрос короткий, но экспорт ZIP с
рисунками может идти дольше). Конфиги nginx в репозитории не менялись.

Ресурсы: рассчитано на 1 vCPU / 1 ГБ. Пиковая память воркера на box — 98,5 МБ (11 seed), см. `docs/research_contour/PERF.md`.

## Если число не 298,67

`verify` печатает версии python/numpy, `config_hash` и расхождения по каждой ячейке таблицы 13.

1. Проверьте версию numpy: должна быть **2.5.5** (`python -c "import numpy; print(numpy.__version__)"`).
   Поток `numpy.random.Generator` может отличаться между версиями — это главный источник расхождения (риск R-1).
2. Эталон получен на Python 3.13.5 + numpy 2.5.5. Образ Docker — `python:3.12-slim`; на 3.12 прогон
   **не проверялся** (Docker на машине разработки недоступен). Если на 3.12 число иное, запишите вывод verify и
   сообщите — не подгоняйте параметры.
3. Проверьте, что `backend/app/metaplanner/default_config.yaml` и `optimize.py` не менялись: `verify` и вкладка
   «Окружение» сверяют sha256 `optimize.py`.
