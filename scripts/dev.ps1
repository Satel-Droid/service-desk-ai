<#
.SYNOPSIS
  scripts/dev.ps1 — запуск сервера разработки (uvicorn с автоперезагрузкой).
.DESCRIPTION
  Использование: scripts\dev.ps1 [-BindHost 127.0.0.1] [-Port 8000]
  Требуется scripts\setup.ps1. Откройте http://127.0.0.1:8000/ (Swagger: /docs).

  Парный скрипт для Linux/macOS: scripts/dev.sh
#>
[CmdletBinding()]
param(
  [string]$BindHost = '127.0.0.1',
  [int]$Port = 8000,
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
Set-Location $Backend
& (Get-Py) -m uvicorn app.main:app --reload --host $BindHost --port $Port
exit $LASTEXITCODE
