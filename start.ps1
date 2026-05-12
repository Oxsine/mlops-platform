# Запуск MLOps Platform (Windows PowerShell)
#   .\start.ps1              — полная пересборка и запуск
#   .\start.ps1 -Quick       — только up, без пересборки
#   .\start.ps1 -Build       — явная пересборка (по умолчанию и так)

param(
    [switch]$Quick,
    [switch]$Build
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "MLOps Platform — запуск..." -ForegroundColor Cyan
Write-Host ""

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Ошибка: Docker не установлен." -ForegroundColor Red
    Write-Host "Установите Docker Desktop: https://www.docker.com/products/docker-desktop"
    exit 1
}

$null = docker compose version 2>&1
$compose = if ($?) { "docker compose" } else { "docker-compose" }

# По умолчанию — полная пересборка. -Quick — только up. -Build — явно полная (перекрывает -Quick).
if ($Build) {
    $doFull = $true
} elseif ($Quick) {
    $doFull = $false
} else {
    $doFull = $true
}

if ($doFull) {
    Write-Host "Полная пересборка образов без кеша Docker." -ForegroundColor Yellow
}

Write-Host "Запуск сервисов..."
if ($doFull) {
    Invoke-Expression "$compose build --no-cache"
    Invoke-Expression "$compose up -d --force-recreate"
} else {
    Invoke-Expression "$compose up -d"
}

function Wait-Url([string]$Url, [string]$Label, [int]$Retries = 45) {
    for ($i = 0; $i -lt $Retries; $i++) {
        try {
            Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 3 | Out-Null
            Write-Host "$Label готов: $Url"
            return $true
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    Write-Host "Ошибка: $Label не отвечает: $Url" -ForegroundColor Red
    return $false
}

Write-Host ""
Write-Host "Проверка доступности сервисов..."
$backendReady = Wait-Url -Url "http://localhost:8000/health" -Label "Backend health"
if (-not $backendReady) { exit 1 }
$frontendReady = Wait-Url -Url "http://localhost:5173" -Label "Frontend"
if (-not $frontendReady) { exit 1 }

Write-Host ""
Write-Host "Готово! Открываю http://localhost:5173 в браузере..."
Start-Process "http://localhost:5173"
Write-Host ""
Write-Host "Ссылки:"
Write-Host "  Frontend:  http://localhost:5173"
Write-Host "  API:       http://localhost:8000"
Write-Host "  Swagger:   http://localhost:8000/docs"
Write-Host "  Jupyter:   http://localhost:8888"
Write-Host ""
Write-Host "Если параллельно запущен npm run dev на :5173, в браузере будет dev-сборка, не Docker."
Write-Host ""
Write-Host "Остановка: $compose down"
