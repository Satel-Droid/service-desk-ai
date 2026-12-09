#!/usr/bin/env bash
# Контрольный вывод: OK  F_total=298.67  greedy=470.37  conservative=2096.19  (λ=0.40), код выхода 0/1.
#   verify.sh                 — внутри контейнера api (docker compose)
#   verify.sh --local [PY]    — без Docker, интерпретатором PY (по умолчанию backend/.venv/bin/python или python3)
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$(cd "$HERE/../../backend" && pwd)"
cd "$BACKEND"

if [ "${1:-}" = "--local" ]; then
  PY="${2:-}"
  if [ -z "$PY" ]; then if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; fi
  echo "verify (локально): $("$PY" -c 'import sys; print(sys.executable)')"
  "$PY" -m app.research_contour.cli verify
  exit $?
fi

if docker compose version >/dev/null 2>&1; then DC=(docker compose); elif command -v docker-compose >/dev/null 2>&1; then DC=(docker-compose); else
  echo "docker compose не найден — запустите: $0 --local"; exit 2; fi
"${DC[@]}" exec -T api python -m app.research_contour.cli verify
