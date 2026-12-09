# Скрипты управления

Каталог `scripts/` содержит пары скриптов: `*.sh` (Linux/macOS, bash) и `*.ps1` (Windows, PowerShell). В каждом — русский заголовок
и справка: `--help` для bash, `-Help` для PowerShell.

| Скрипт | Что делает |
|---|---|
| `setup` | создаёт venv, ставит зависимости, формирует `backend/.env` со случайными паролями демо-учёток |
| `dev` | запускает uvicorn с автоперезагрузкой (`--host`, `--port`; PowerShell: `-BindHost`, `-Port`) |
| `test` | запускает pytest; любые аргументы передаются дальше |
| `docker` | `build`, `up`, `down`, `restart`, `logs`, `ps`, `verify` для `backend/docker-compose.yml` |
| `backup` | архив `backend/data` и `backend/research_runs` в `backups/` (`--stop` — с остановкой контейнера) |
| `restore` | восстановление из архива; текущие данные сохраняются как `*.before-restore-<время>` |
| `reset-demo` | сброс демо-данных (с предварительным backup); `--keep-runs` оставляет результаты прогонов |
| `lint` | компиляция всех модулей и `ruff` (минимальный набор правил из `backend/ruff.toml`) |
| `check-secrets` | gitleaks по дереву и истории git + эвристики на ключи и случайно закоммиченные `.env` |

## Примеры

```bash
scripts/setup.sh
scripts/test.sh -q
scripts/docker.sh up && scripts/docker.sh verify
scripts/backup.sh --stop
scripts/check-secrets.sh
```

```powershell
scripts\setup.ps1
scripts\test.ps1 -q
scripts\docker.ps1 up
scripts\check-secrets.ps1
```

## Проверка секретов

`check-secrets` использует конфигурацию `.gitleaks.toml` (стандартные правила gitleaks плюс исключения для заведомых заглушек вроде `change-me-admin`).
Установите gitleaks: https://github.com/gitleaks/gitleaks/releases. Запускайте перед каждым коммитом в публичный репозиторий.
