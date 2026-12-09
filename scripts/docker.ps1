<#
.SYNOPSIS
  scripts/docker.ps1 — управление Docker-стеком (backend\docker-compose.yml).
.DESCRIPTION
  Использование: scripts\docker.ps1 build|up|down|restart|logs|ps|verify
    build — собрать образ;  up — поднять в фоне;  down — остановить (данные сохраняются)
    restart — перезапустить;  logs — журнал;  ps — состояние
    verify — контрольный расчёт исследовательского контура (F_total=298.67)

  Парный скрипт для Linux/macOS: scripts/docker.sh
#>
[CmdletBinding()]
param(
  [Parameter(Position = 0)][ValidateSet('build','up','down','restart','logs','ps','verify')][string]$Command = 'ps',
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
Set-Location $Backend
function Prepare {
  if (-not (Test-Path .env)) { Copy-Item .env.example .env; Write-Host 'создан backend\.env из шаблона — задайте пароли (DEMO_*_PASSWORD)' }
  if (-not (Test-Path access.dat)) { New-Item -ItemType File access.dat | Out-Null }
  New-Item -ItemType Directory -Force data, research_runs | Out-Null
}
switch ($Command) {
  'build'   { Prepare; docker compose build }
  'up'      { Prepare; docker compose up -d --build }
  'down'    { docker compose down }
  'restart' { docker compose restart }
  'logs'    { docker compose logs -f --tail=200 api }
  'ps'      { docker compose ps }
  'verify'  { docker compose exec -T api python -m app.research_contour.cli verify }
}
exit $LASTEXITCODE
