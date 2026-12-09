<#
.SYNOPSIS
  scripts/restore.ps1 — восстановление данных из резервной копии scripts\backup.ps1.
.DESCRIPTION
  Использование: scripts\restore.ps1 -Archive <файл.zip> [-Yes]
  Текущие backend\data и backend\research_runs переименовываются в *.before-restore-<время>.

  Парный скрипт для Linux/macOS: scripts/restore.sh
#>
[CmdletBinding()]
param(
  [string]$Archive = '',
  [switch]$Yes,
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
if (-not $Archive -or -not (Test-Path $Archive)) { Get-Help $PSCommandPath; exit 2 }
$Archive = (Resolve-Path $Archive).Path
if (-not $Yes) { $a = Read-Host "Восстановить данные из $Archive? [y/N]"; if ($a -ne 'y') { exit 1 } }
Set-Location $Backend
$ts = Get-Date -Format 'yyyyMMdd-HHmmss'
foreach ($d in 'data','research_runs') { if (Test-Path $d) { Rename-Item $d "$d.before-restore-$ts" } }
Expand-Archive -Path $Archive -DestinationPath $Backend
Write-Host "восстановлено. Старые данные: backend\*.before-restore-$ts (если сервис в Docker — scripts\docker.ps1 restart)"
