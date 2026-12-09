#!/usr/bin/env bash
# =====================================================================
# scripts/lint.sh — статическая проверка кода (ruff) и компиляция всех модулей.
#
# Использование:
#   scripts/lint.sh [--fix]
#   Правила — backend/ruff.toml (базовый набор: синтаксис, неопределённые имена, неиспользуемые импорты).
#
# Парный скрипт для Windows: scripts/lint.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
cd "$BACKEND"
PY=.venv/bin/python; [ -x "$PY" ] || PY=python3
"$PY" -m compileall -q app experiment tools tests >/dev/null
if [ "${1:-}" = "--fix" ]; then "$PY" -m ruff check --fix .; else "$PY" -m ruff check .; fi
echo "lint: OK"
