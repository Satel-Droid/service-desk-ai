#!/usr/bin/env bash
# Исследовательский контур MetaPlanner: поднять стек и проверить 298,67.
# Идемпотентен: повторный запуск ничего не ломает. Секреты не читает и не печатает.
#   DOMAIN, PROXY_PORT — берутся из окружения (по умолчанию пустые; порт тогда задаёт docker-compose.yml).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$(cd "$HERE/../../backend" && pwd)"
cd "$BACKEND"

command -v docker >/dev/null 2>&1 || { echo "docker не найден. Без Docker: $HERE/verify.sh --local (см. README_ru.md)"; exit 2; }
if docker compose version >/dev/null 2>&1; then DC=(docker compose); elif command -v docker-compose >/dev/null 2>&1; then DC=(docker-compose); else
  echo "docker compose не найден"; exit 2; fi

# .env из шаблона, только если его нет (содержимое не читаем)
[ -f .env ] || { cp .env.example .env; echo "создан backend/.env из .env.example"; }
# пустой access.dat, иначе монтирование тома в docker-compose падает
[ -f access.dat ] || { : > access.dat; echo "создан пустой backend/access.dat"; }
mkdir -p data research_runs

export DOMAIN="${DOMAIN:-}" PROXY_PORT="${PROXY_PORT:-}"
[ -n "$PROXY_PORT" ] || unset PROXY_PORT

"${DC[@]}" build
"${DC[@]}" up -d

echo -n "ожидание /ready"
for _ in $(seq 1 90); do
  if "${DC[@]}" exec -T api python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=3).status == 200 else 1)" >/dev/null 2>&1; then
    echo " — готово"; exec "$HERE/verify.sh"
  fi
  echo -n "."; sleep 2
done
echo; echo "сервис не ответил на /ready за 180 с: ${DC[*]} logs api"; exit 1
