#!/usr/bin/env bash
# =====================================================================
# scripts/setup.sh — установка окружения для разработки.
#
# Использование:
#   scripts/setup.sh [--python python3]
#   
#   Что делает (идемпотентно):
#     1) создаёт backend/.venv и ставит зависимости (requirements.txt + requirements-dev.txt);
#     2) создаёт backend/.env из .env.example, если его нет, и генерирует случайные
#        пароли демо-учёток (DEMO_*_PASSWORD) — они печатаются один раз;
#     3) создаёт пустой backend/access.dat и каталоги data/, research_runs/.
#   Существующий .env не перезаписывается.
#
# Парный скрипт для Windows: scripts/setup.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
PY=python3
if [ "${1:-}" = "--python" ]; then PY="${2:?укажите интерпретатор}"; fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' || { echo "нужен Python 3.12 или новее (numpy 2.5.5 не ставится на более старые). Укажите --python <интерпретатор>"; exit 1; }
cd "$BACKEND"
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt -r requirements-dev.txt
if [ ! -f .env ]; then
  cp .env.example .env
  for role in requester operator admin; do
    ROLE="$(echo "$role" | tr '[:lower:]' '[:upper:]')"
    pw="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(12))')"
    sed -i.bak "s|^DEMO_${ROLE}_PASSWORD=.*|DEMO_${ROLE}_PASSWORD=$pw|" .env
    echo "  демо-учётка $role: пароль $pw  (сохранён в backend/.env)"
  done
  rm -f .env.bak
  echo "создан backend/.env — проверьте LLM_API_KEY и другие параметры"
else
  echo "backend/.env уже есть — не трогаю"
fi
[ -f access.dat ] || : > access.dat
mkdir -p data research_runs
echo "готово. Запуск: scripts/dev.sh"
