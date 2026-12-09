# Скрипты имитационного эксперимента BPSO (к Приложению Ж)

Тонкие обёртки над `app/research_contour/engine.py` — тем же модулем, которым пользуются
API, UI-воркер и CLI исследовательского контура, поэтому числа совпадают (тест T-15).

    cd backend
    python experiment/bpso_trace.py --check  # трасса роя (seed 42) + 11 запусков; F_total = optimize() = 298,67
    python experiment/noise_check.py         # 100 повторных оценок итогового плана
    python experiment/landscape_slice.py     # срез ландшафта 21×21 около gbest
    python experiment/pso_test.py            # непрерывный PSO на функции Растригина
    python experiment/make_figures.py        # рисунки Ж.1–Ж.7 (нужен matplotlib: requirements-research.txt)

Вывод — в `RC_DATA_DIR/experiment_out` (по умолчанию `backend/data/research_contour/experiment_out`, в .gitignore),
либо в каталог `--out`. Соответствие файлов рисункам: zh1 → Ж.1, zh2 → Ж.2, zh5 → Ж.3, zh6 → Ж.4, zh3 → Ж.5, zh4 → Ж.6, zh7 → Ж.7.
