#!/usr/bin/env bash
# =====================================================================
# scripts/reset-demo.sh — сброс демо-данных: удалить БД SQLite и результаты прогонов, чтобы при старте создать демо заново.
#
# Использование:
#   scripts/reset-demo.sh [--yes] [--keep-runs]
#     --keep-runs — не удалять research_runs и журнал исследовательского контура
#   Перед удалением делается резервная копия (scripts/backup.sh).
#   Демо пересоздаётся при следующем старте, если в .env DEMO_SEED=true.
#
# Парный скрипт для Windows: scripts/reset-demo.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
YES=0; KEEP=0
for a in "$@"; do case "$a" in --yes) YES=1;; --keep-runs) KEEP=1;; *) echo "неизвестный аргумент: $a"; exit 2;; esac; done
if [ $YES -ne 1 ]; then read -r -p "Удалить демо-БД и данные (будет сделан backup)? [y/N] " a; [ "$a" = "y" ] || exit 1; fi
"$ROOT/scripts/backup.sh" || true
cd "$BACKEND"
RUNNING=0; if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' 2>/dev/null | grep -q '^service_desk_ai$'; then RUNNING=1; "$ROOT/scripts/docker.sh" down; fi
rm -f data/*.db data/*.db-journal service_desk.db
rm -rf data/uploads
if [ $KEEP -ne 1 ]; then rm -rf research_runs data/research_contour simulation_runs metaplanner; fi
mkdir -p data research_runs
[ $RUNNING -eq 1 ] && "$ROOT/scripts/docker.sh" up || true
echo "демо-данные сброшены. Запустите сервис — БД будет создана заново."
