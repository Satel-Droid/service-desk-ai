<#
.SYNOPSIS
  scripts/lint.ps1 — статическая проверка кода (ruff) и компиляция всех модулей.
.DESCRIPTION
  Использование: scripts\lint.ps1 [-Fix]
  Правила — backend\ruff.toml.

  Парный скрипт для Linux/macOS: scripts/lint.sh
#>
[CmdletBinding()]
param(
  [switch]$Fix,
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
Set-Location $Backend
$py = Get-Py
& $py -m compileall -q app experiment tools tests | Out-Null
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($Fix) { & $py -m ruff check --fix . } else { & $py -m ruff check . }
if ($LASTEXITCODE -eq 0) { Write-Host 'lint: OK' }
exit $LASTEXITCODE
