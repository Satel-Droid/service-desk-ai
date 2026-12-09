#!/usr/bin/env bash
# =====================================================================
# scripts/dev.sh — запуск сервера разработки (uvicorn с автоперезагрузкой).
#
# Использование:
#   scripts/dev.sh [--host 127.0.0.1] [--port 8000]
#   Требуется scripts/setup.sh. Откройте http://127.0.0.1:8000/ (Swagger: /docs).
#
# Парный скрипт для Windows: scripts/dev.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
HOST=127.0.0.1; PORT=8000
while [ $# -gt 0 ]; do case "$1" in --host) HOST="$2"; shift 2;; --port) PORT="$2"; shift 2;; *) echo "неизвестный аргумент: $1"; exit 2;; esac; done
cd "$BACKEND"
PY=.venv/bin/python; [ -x "$PY" ] || PY=python3
exec "$PY" -m uvicorn app.main:app --reload --host "$HOST" --port "$PORT"
