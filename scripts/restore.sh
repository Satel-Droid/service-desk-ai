#!/usr/bin/env bash
# =====================================================================
# scripts/restore.sh — восстановление данных из резервной копии scripts/backup.sh.
#
# Использование:
#   scripts/restore.sh <архив.tar.gz> [--yes]
#   Текущие backend/data и backend/research_runs переименовываются в *.before-restore-<время>.
#   Docker-стек на время восстановления останавливается, если он запущен.
#
# Парный скрипт для Windows: scripts/restore.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
ARCHIVE="${1:-}"; [ -n "$ARCHIVE" ] && [ -f "$ARCHIVE" ] || { usage; exit 2; }
ARCHIVE="$(cd "$(dirname "$ARCHIVE")" && pwd)/$(basename "$ARCHIVE")"
if [ "${2:-}" != "--yes" ]; then read -r -p "Восстановить данные из $ARCHIVE? [y/N] " a; [ "$a" = "y" ] || exit 1; fi
cd "$BACKEND"
RUNNING=0; if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' 2>/dev/null | grep -q '^service_desk_ai$'; then RUNNING=1; "$ROOT/scripts/docker.sh" down; fi
TS="$(date +%Y%m%d-%H%M%S)"
for d in data research_runs; do [ -d "$d" ] && mv "$d" "$d.before-restore-$TS"; done
tar xzf "$ARCHIVE"
[ $RUNNING -eq 1 ] && "$ROOT/scripts/docker.sh" up || true
echo "восстановлено. Старые данные: backend/*.before-restore-$TS"
