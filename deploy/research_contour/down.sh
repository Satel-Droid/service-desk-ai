#!/usr/bin/env bash
# Остановить стек. Данные (backend/data, в т.ч. data/research_contour) сохраняются.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE/../../backend"
if docker compose version >/dev/null 2>&1; then docker compose down; else docker-compose down; fi
