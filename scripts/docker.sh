#!/usr/bin/env bash
# =====================================================================
# scripts/docker.sh — управление Docker-стеком (backend/docker-compose.yml).
#
# Использование:
#   scripts/docker.sh build|up|down|restart|logs|ps|verify
#     build    — собрать образ
#     up       — поднять в фоне (создаст .env/access.dat при отсутствии)
#     down     — остановить (данные в backend/data сохраняются)
#     restart  — перезапустить
#     logs     — журнал сервиса (Ctrl+C — выход)
#     ps       — состояние
#     verify   — контрольный расчёт исследовательского контура (F_total=298.67)
#
# Парный скрипт для Windows: scripts/docker.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
cd "$BACKEND"
if docker compose version >/dev/null 2>&1; then DC=(docker compose); elif command -v docker-compose >/dev/null 2>&1; then DC=(docker-compose); else echo "docker compose не найден"; exit 2; fi
prepare() { [ -f .env ] || { cp .env.example .env; echo "создан backend/.env из шаблона — задайте пароли (DEMO_*_PASSWORD)"; }; [ -f access.dat ] || : > access.dat; mkdir -p data research_runs; }
case "${1:-}" in
  build) prepare; "${DC[@]}" build ;;
  up) prepare; "${DC[@]}" up -d --build ;;
  down) "${DC[@]}" down ;;
  restart) "${DC[@]}" restart ;;
  logs) "${DC[@]}" logs -f --tail=200 api ;;
  ps) "${DC[@]}" ps ;;
  verify) "${DC[@]}" exec -T api python -m app.research_contour.cli verify ;;
  *) usage; exit 2 ;;
esac
