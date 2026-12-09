# Запуск и развёртывание

## Docker

```bash
scripts/docker.sh up        # Windows: scripts\docker.ps1 up
scripts/docker.sh logs
scripts/docker.sh verify    # контрольный расчёт BPSO: F_total=298.67
scripts/docker.sh down
```

`up` при отсутствии создаёт `backend/.env` из шаблона (**задайте пароли и ключи до публикации**), пустой `access.dat` и
каталоги данных. Контейнер слушает только `127.0.0.1:18081` (меняется `PROXY_PORT`), наружу его должен публиковать
обратный прокси. Данные хранятся на хосте в `backend/data/` и `backend/research_runs/` (тома).

Образ собирается из `backend/Dockerfile` (python:3.12-slim, зависимости из `requirements.txt`). В образ не попадают
`.env`, `access.dat`, данные и тесты (см. `backend/.dockerignore`). Проверка здоровья — `GET /ready`.

> Docker-образ в рамках подготовки репозитория на машине без Docker не собирался; первая сборка может потребовать
> правок. Расхождение версий Python (3.12 в образе против 3.13, на которой получены эталонные числа) описано в
> [Исследовательский контур](Research-Contour-and-BPSO.md).

## nginx + TLS

Пример конфигурации — `deploy/nginx/service-desk-ai.conf.example` (HTTP→HTTPS, прокси на контейнер, таймауты для долгих
AI-запросов и экспорта ZIP).

```bash
sudo cp deploy/nginx/service-desk-ai.conf.example /etc/nginx/sites-available/service-desk-ai.conf
sudo sed -i 's#__DOMAIN__#service-desk.example.com#g; s#__UPSTREAM__#127.0.0.1:18081#g' /etc/nginx/sites-available/service-desk-ai.conf
sudo ln -s /etc/nginx/sites-available/service-desk-ai.conf /etc/nginx/sites-enabled/
sudo certbot certonly --nginx -d service-desk.example.com   # получить сертификат Let's Encrypt
sudo nginx -t && sudo systemctl reload nginx
```

Замените `service-desk.example.com` на свой домен. Для исследовательского контура нужен `proxy_read_timeout` не менее 120 с.

## Чек-лист перед публикацией стенда

- [ ] заданы сильные пароли `DEMO_*_PASSWORD` (или демо-учётки не создаются);
- [ ] `LLM_API_KEY` хранится только в `.env` / секретах оркестратора;
- [ ] порт контейнера не открыт наружу (только `127.0.0.1`), доступ через TLS;
- [ ] ограничен CORS (в `main.py` сейчас `allow_origins=['*']` — подходит для демо, не для боя);
- [ ] настроено резервное копирование (`scripts/backup.sh` по cron);
- [ ] прочитан [SECURITY.md](../../SECURITY.md).

## Резервные копии и восстановление

```bash
scripts/backup.sh --stop                       # архив backups/service-desk-data-<время>.tar.gz
scripts/restore.sh backups/service-desk-data-20260101-120000.tar.gz
```

Для консистентной копии SQLite используйте `--stop` (остановка контейнера на время копирования).

## Обновление

```bash
git pull
scripts/backup.sh --stop
scripts/docker.sh up       # пересборка образа и перезапуск
```
Схема БД обновляется «мягкими» миграциями при старте (`db.init_db`).
