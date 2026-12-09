<#
.SYNOPSIS
  scripts/setup.ps1 — установка окружения для разработки (Windows).
.DESCRIPTION
  Использование: scripts\setup.ps1 [-Python python]
  1) создаёт backend\.venv и ставит зависимости (requirements.txt + requirements-dev.txt);
  2) создаёт backend\.env из .env.example, если его нет, и генерирует случайные пароли
     демо-учёток (DEMO_*_PASSWORD) — они печатаются один раз;
  3) создаёт пустой backend\access.dat и каталоги data\, research_runs\.
  Существующий .env не перезаписывается.

  Парный скрипт для Linux/macOS: scripts/setup.sh
#>
[CmdletBinding()]
param(
  [string]$Python = 'python',
  [switch]$Help
)
$ErrorActionPreference = 'Stop'
if ($Help) { Get-Help $PSCommandPath -Detailed; exit 0 }
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
function Get-Py { $v = Join-Path $Backend '.venv\Scripts\python.exe'; if (Test-Path $v) { $v } else { 'python' } }
& $Python -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"
if ($LASTEXITCODE -ne 0) { throw 'нужен Python 3.12 или новее (numpy 2.5.5 не ставится на более старые). Укажите -Python <путь к python.exe>' }
Set-Location $Backend
if (-not (Test-Path .venv)) { & $Python -m venv .venv }
$py = Get-Py
& $py -m pip install -q --upgrade pip
& $py -m pip install -q -r requirements.txt -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'pip install завершился с ошибкой' }
if (-not (Test-Path .env)) {
  $text = Get-Content .env.example -Raw -Encoding UTF8
  foreach ($role in 'requester','operator','admin') {
    $pw = & $py -c "import secrets; print(secrets.token_urlsafe(12))"
    $text = $text -replace "(?m)^DEMO_$($role.ToUpper())_PASSWORD=.*$", "DEMO_$($role.ToUpper())_PASSWORD=$pw"
    Write-Host "  демо-учётка $($role): пароль $pw  (сохранён в backend\.env)"
  }
  [IO.File]::WriteAllText((Join-Path $Backend '.env'), $text, (New-Object Text.UTF8Encoding $false))
  Write-Host 'создан backend\.env — проверьте LLM_API_KEY и другие параметры'
} else { Write-Host 'backend\.env уже есть — не трогаю' }
if (-not (Test-Path access.dat)) { New-Item -ItemType File access.dat | Out-Null }
New-Item -ItemType Directory -Force data, research_runs | Out-Null
Write-Host 'готово. Запуск: scripts\dev.ps1'
