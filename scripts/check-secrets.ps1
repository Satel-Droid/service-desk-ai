<#
.SYNOPSIS
  scripts/check-secrets.ps1 — поиск секретов в рабочем дереве и истории git (gitleaks).
.DESCRIPTION
  Использование: scripts\check-secrets.ps1 [-NoHistory]
  Нужен gitleaks.exe в PATH (https://github.com/gitleaks/gitleaks/releases).
  Код выхода 0 — чисто, 1 — найдены подозрительные строки.

  Парный скрипт для Linux/macOS: scripts/check-secrets.sh
#>
[CmdletBinding()]
param(
  [switch]$NoHistory,
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
Set-Location $Root
if (-not (Get-Command gitleaks -ErrorAction SilentlyContinue)) { Write-Host 'gitleaks не найден: установите его (см. -Help)'; exit 2 }
$rc = 0
gitleaks dir . --no-banner --redact -c .gitleaks.toml; if ($LASTEXITCODE -ne 0) { $rc = 1 }
if (-not $NoHistory -and (Test-Path .git)) { gitleaks git . --no-banner --redact -c .gitleaks.toml; if ($LASTEXITCODE -ne 0) { $rc = 1 } }
$tracked = git ls-files 2>$null | Select-String -Pattern '(^|/)\.env$|access\.dat$'
if ($tracked) { Write-Host 'в git попал .env или access.dat!'; $rc = 1 }
if ($rc -eq 0) { Write-Host 'check-secrets: чисто' } else { Write-Host 'check-secrets: НАЙДЕНЫ ПОДОЗРИТЕЛЬНЫЕ СТРОКИ' }
exit $rc
