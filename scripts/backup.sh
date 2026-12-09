#!/usr/bin/env bash
# =====================================================================
# scripts/backup.sh — резервная копия данных (каталоги backend/data и backend/research_runs).
#
# Использование:
#   scripts/backup.sh [--stop] [--out backups]
#     --stop  — на время копирования остановить Docker-стек (рекомендуется для SQLite)
#   Результат: backups/service-desk-data-ГГГГММДД-ЧЧММСС.tar.gz
#
# Парный скрипт для Windows: scripts/backup.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
OUT="$ROOT/backups"; STOP=0
while [ $# -gt 0 ]; do case "$1" in --stop) STOP=1; shift;; --out) OUT="$2"; shift 2;; *) echo "неизвестный аргумент: $1"; exit 2;; esac; done
mkdir -p "$OUT"
cd "$BACKEND"
[ $STOP -eq 1 ] && "$ROOT/scripts/docker.sh" down || true
FILE="$OUT/service-desk-data-$(date +%Y%m%d-%H%M%S).tar.gz"
DIRS=(); for d in data research_runs; do [ -d "$d" ] && DIRS+=("$d"); done
[ ${#DIRS[@]} -gt 0 ] || { echo "нечего копировать: нет backend/data и backend/research_runs"; exit 1; }
tar czf "$FILE" "${DIRS[@]}"
[ $STOP -eq 1 ] && "$ROOT/scripts/docker.sh" up || true
echo "резервная копия: $FILE"
