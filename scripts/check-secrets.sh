#!/usr/bin/env bash
# =====================================================================
# scripts/check-secrets.sh — поиск секретов в рабочем дереве и истории git (gitleaks) + быстрые grep-проверки.
#
# Использование:
#   scripts/check-secrets.sh [--no-history]
#   Нужен gitleaks (https://github.com/gitleaks/gitleaks) в PATH.
#   Код выхода 0 — чисто, 1 — найдены подозрительные строки.
#
# Парный скрипт для Windows: scripts/check-secrets.ps1
# =====================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
usage() { awk 'NR>2 && /^# ====/{exit} NR>2{sub(/^# ?/,""); print}' "$0"; }
case "${1:-}" in -h|--help) usage; exit 0;; esac
cd "$ROOT"
RC=0
command -v gitleaks >/dev/null 2>&1 || { echo "gitleaks не найден: установите его (см. --help)"; exit 2; }
gitleaks dir . --no-banner --redact -c .gitleaks.toml || RC=1
if [ "${1:-}" != "--no-history" ] && [ -d .git ]; then gitleaks git . --no-banner --redact -c .gitleaks.toml || RC=1; fi
# Быстрые эвристики: ключи OpenAI-формата, приватные ключи, реальные .env
if git ls-files 2>/dev/null | grep -E '(^|/)\.env$|access\.dat$' ; then echo "в git попал .env или access.dat!"; RC=1; fi
if grep -rInE "sk-[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----" --exclude-dir=.git --exclude-dir=.venv . ; then RC=1; fi
[ $RC -eq 0 ] && echo "check-secrets: чисто" || echo "check-secrets: НАЙДЕНЫ ПОДОЗРИТЕЛЬНЫЕ СТРОКИ"
exit $RC
