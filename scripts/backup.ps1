<#
.SYNOPSIS
  scripts/backup.ps1 — резервная копия данных (backend\data и backend\research_runs).
.DESCRIPTION
  Использование: scripts\backup.ps1 [-Stop] [-Out backups]
    -Stop — на время копирования остановить Docker-стек (рекомендуется для SQLite)
  Результат: backups\service-desk-data-ГГГГММДД-ЧЧММСС.zip

  Парный скрипт для Linux/macOS: scripts/backup.sh
#>
[CmdletBinding()]
param(
  [switch]$Stop,
  [string]$Out = '',
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
if (-not $Out) { $Out = Join-Path $Root 'backups' }
New-Item -ItemType Directory -Force $Out | Out-Null
Set-Location $Backend
if ($Stop) { & (Join-Path $PSScriptRoot 'docker.ps1') down }
$dirs = @('data','research_runs') | Where-Object { Test-Path $_ }
if (-not $dirs) { Write-Host 'нечего копировать: нет backend\data и backend\research_runs'; exit 1 }
$file = Join-Path $Out ("service-desk-data-{0}.zip" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
Compress-Archive -Path $dirs -DestinationPath $file
if ($Stop) { & (Join-Path $PSScriptRoot 'docker.ps1') up }
Write-Host "резервная копия: $file"
