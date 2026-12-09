# История изменений

Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/).

## [Unreleased]

## [0.6.2] — первая публичная подготовка

### Добавлено
- Чистый репозиторий для открытой публикации без старой истории: исходный код, Dockerfile, docker-compose, миграции «на лету» (`db.init_db`).
- Русская вики `docs/wiki/` (обзор, архитектура с диаграммами mermaid, установка, конфигурация, развёртывание, API, BPSO и исследовательский контур, скрипты, тесты, FAQ).
- Скрипты управления `scripts/` (bash + PowerShell): setup, dev, test, docker, backup, restore, reset-demo, lint, check-secrets.
- Подробные русские комментарии и docstring ключевых модулей (BPSO, исследовательский контур, AI-анализ, маршруты API).
- `.env.example` со всеми переменными, `.gitleaks.toml`, `.gitattributes` (LF), `ruff.toml`, `SECURITY.md`, `PUBLICATION_CHECKLIST.md`.

### Изменено
- Пароли демо-учёток больше не зашиты в код: задаются переменными `DEMO_REQUESTER_PASSWORD`, `DEMO_OPERATOR_PASSWORD`, `DEMO_ADMIN_PASSWORD`; без пароля учётка не создаётся.
- Эндпоинт списка демо-аккаунтов не возвращает зашитые пароли.
- Адреса и пути частной инфраструктуры заменены на нейтральные (`example.com`, `Path.home()`, плейсхолдеры).
- Тест рукописного кириллического скана пропускается при отсутствии шрифта с кириллицей.

### Исключено из репозитория
Журналы, БД, данные пользователей, материалы работы (docx/pptx/pdf), архивы, старые патчи, скрипты деплоя на частный сервер, скриншоты.

### Исправлено для Windows
- Добавлена зависимость `tzdata` для Windows (без неё `ZoneInfo('Europe/Moscow')` падал при сборе тестов).
- `store.write_json_atomic`: на Windows `os.replace` повторяется, если файл в этот момент открыт читателем.
- Тесты CLI читают вывод дочернего процесса в UTF-8 (иначе на Windows ломается `(λ=0.40)`).
- Тест `test_t14_check_additive` пропускается: `tools/check_additive.py` в публичный репозиторий не входит.

### Проверки при подготовке
- pytest, свежий клон, Linux, Python 3.13: **129 passed, 3 skipped, 0 failed** (пропуски: шрифт с кириллицей, `tools/check_additive.py` отсутствует, scipy не установлен).
- pytest, Windows, Python 3.13.5: **130 passed, 2 skipped, 0 failed** (пропуски: `tools/check_additive.py`, scipy).
- ruff: без замечаний. gitleaks 8.30.1: дерево и история — без находок.
