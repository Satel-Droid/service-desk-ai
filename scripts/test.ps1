<#
.SYNOPSIS
  scripts/test.ps1 — запуск автотестов (pytest).
.DESCRIPTION
  Использование: scripts\test.ps1 [аргументы pytest]
  Примеры: scripts\test.ps1 -q;  scripts\test.ps1 tests/test_api.py -k login
  Тестам не нужны ключи LLM и сеть.

  Парный скрипт для Linux/macOS: scripts/test.sh
#>
[CmdletBinding()]
param(
  [Parameter(ValueFromRemainingArguments = $true)][string[]]$PytestArgs,
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
Set-Location $Backend
& (Get-Py) -m pytest -p no:cacheprovider @PytestArgs
exit $LASTEXITCODE
