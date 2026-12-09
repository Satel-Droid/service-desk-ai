<#
.SYNOPSIS
  scripts/reset-demo.ps1 — сброс демо-данных: удалить БД SQLite и результаты прогонов, чтобы при старте создать демо заново.
.DESCRIPTION
  Использование: scripts\reset-demo.ps1 [-Yes] [-KeepRuns]
    -KeepRuns — не удалять research_runs и журнал исследовательского контура
  Перед удалением делается резервная копия (scripts\backup.ps1).
  Демо пересоздаётся при следующем старте, если в .env DEMO_SEED=true.

  Парный скрипт для Linux/macOS: scripts/reset-demo.sh
#>
[CmdletBinding()]
param(
  [switch]$Yes,
  [switch]$KeepRuns,
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
if (-not $Yes) { $a = Read-Host 'Удалить демо-БД и данные (будет сделан backup)? [y/N]'; if ($a -ne 'y') { exit 1 } }
try { & (Join-Path $PSScriptRoot 'backup.ps1') } catch { Write-Host "backup пропущен: $_" }
Set-Location $Backend
Remove-Item -Force -ErrorAction SilentlyContinue data\*.db, data\*.db-journal, service_desk.db
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue data\uploads
if (-not $KeepRuns) { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue research_runs, data\research_contour, simulation_runs, metaplanner }
New-Item -ItemType Directory -Force data, research_runs | Out-Null
Write-Host 'демо-данные сброшены. Запустите сервис — БД будет создана заново.'
