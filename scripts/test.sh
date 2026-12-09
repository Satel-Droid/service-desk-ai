#!/usr/bin/env bash
# =====================================================================
# scripts/test.sh — запуск автотестов (pytest).
#
# Использование:
#   scripts/test.sh [аргументы pytest]
#   Примеры: scripts/test.sh -q;  scripts/test.sh tests/test_api.py -k login
#   Тестам не нужны ключи LLM и сеть; БД создаётся во временном файле.
#
# Парный скрипт для Windows: scripts/test.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
cd "$BACKEND"
PY=.venv/bin/python; [ -x "$PY" ] || PY=python3
exec "$PY" -m pytest -p no:cacheprovider "$@"
