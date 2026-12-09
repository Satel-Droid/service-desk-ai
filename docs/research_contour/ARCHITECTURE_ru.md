# Архитектура исследовательского контура

```
 браузер /research-contour (vanilla JS, SVG + canvas 3D, без сборки)
        │  REST /api/research-contour/*  (Bearer, роли operator/admin; apply/rollback — admin)
        ▼
 app/research_contour/api.py ──► store.py (журнал на диске, экспорт JSON/CSV/ZIP)
        │                    └─► apply.py (backup → payload MetaPlanner → history.jsonl; rollback побайтно)
        ▼
 jobs.py: JobManager (поток-диспетчер, очередь FIFO ≤ 5, RC_MAX_WORKERS, таймаут, отмена)
        │  отдельный процесс (multiprocessing spawn) на задание
        ▼
 engine.py  ◄── тот же модуль у API-воркера, CLI (cli.py) и скриптов backend/experiment/*.py
   ├─ traced_bpso(): реплика optimize() с тем же порядком обращений к ГСЧ + кадры по итерациям
   ├─ baseline(): greedy / conservative (функции MetaPlanner), random_search() (бюджет = evals гибрида)
   ├─ noise_reevals(), landscape(), pca_projection(), rastrigin_pso()
   ├─ stats.py: describe(), welch_diff() (t-квантиль численно, сверен со scipy в тесте T-10)
   └─ workload.py: сценарии нагрузки гл. 4 → config_dict
        │
        ▼
 app/metaplanner/* (код студента, не изменён): config, encoding, objective, optimize, readable, io
```

Воркер пишет в `RC_DATA_DIR/runs/<run_id>/`: `run.json` (запрос, окружение, итоги), `progress.json`, `frames.jsonl`
(кадр на итерацию, UI опрашивает каждые 500 мс), `analysis.json` (история, PCA, срез, Растригин), `vectors.json`,
`positions.npz`, `console.txt`. Запись атомарная (tmp + rename). Идемпотентность — по `config_hash` нормализованного
запроса (повтор открывает существующий прогон; «Пересчитать» — `force`).

Применение плана: копия файлов артефактов MetaPlanner в `RC_DATA_DIR/applied/bk-…/` + manifest c sha256 →
payload строится существующей функцией MetaPlanner с `source='research_contour:<run_id>'` (в `metadata.source`
и первой строке `readable_plan`) → запись `history.jsonl`. Откат восстанавливает файлы побайтно и удаляет созданные
применением; повторный откат — 409; несовместимая структура (ресурсы/классы/слоты) — 422.

## Модуль → файл → рисунок/таблица записки

| Что | Файл | Записка |
|---|---|---|
| Детерминированный режим, сверка с эталоном | `engine.table12`, `engine.compare_reference`, `cli.py verify` | табл. 13 |
| Трасса роя, gbest/pbest/текущие | `engine.traced_bpso`, `experiment/bpso_trace.py` | рис. Ж.3 (а, б) |
| Разнообразие D_H, D_g, H, \|v\| | `engine._diversity` | рис. Ж.4 |
| PCA-проекция траекторий | `engine.pca_projection` | рис. Ж.5 |
| Срез ландшафта около gbest | `engine.landscape`, `experiment/landscape_slice.py` | рис. Ж.6 |
| PSO на функции Растригина | `engine.rastrigin_pso`, `experiment/pso_test.py` | рис. Ж.1, Ж.2, Ж.7 |
| Повторная оценка плана (шум) | `engine.noise_reevals`, `experiment/noise_check.py` | текст гл. 4 / Прил. Ж |
| Статистика по seed, Уэлч | `stats.py`, `engine.run_experiment` | (новое; формулировки — решение руководителя) |
| Рисунки matplotlib (опционально) | `experiment/make_figures.py`, `figures.py` | Ж.1–Ж.7 |
| UI | `app/static/research_contour/{index.html, assets/app.js, assets/styles.css}` | скриншоты для п. 4.7.6 |

## Изменения существующих файлов (touch-list, только добавления)

`app/main.py` (+2 строки: импорт и `include_router`), `app/static/app.js` (+1 пункт меню), три HTML MetaPlanner
(+1 ссылка), `.gitignore` (+5 строк: пустая, комментарий, 3 пути), `README.md` (+раздел в конце), `requirements.txt` (`numpy>=1.26` →
`numpy==2.5.5` — единственная не-добавочная правка, разрешена руководителем). Проверка — `tools/check_additive.py`.
