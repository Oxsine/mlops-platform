@echo off
chcp 65001 >nul 2>&1
REM MLOps Platform - Windows
REM   start.bat              — полная пересборка и запуск
REM   start.bat --quick      — только up, без пересборки
REM   start.bat --build|-b   — явная пересборка (как без флагов)

cd /d "%~dp0"

echo MLOps Platform - starting...
echo.

docker --version >nul 2>&1
if errorlevel 1 (
  echo Error: Docker not installed.
  echo Install Docker Desktop: https://www.docker.com/products/docker-desktop
  pause
  exit /b 1
)

docker compose version >nul 2>&1
if errorlevel 1 (
  set COMPOSE=docker-compose
) else (
  set COMPOSE=docker compose
)

set QUICK=
if /i "%~1"=="--quick" set QUICK=1
if /i "%~1"=="-q" set QUICK=1

set DO_FULL_BUILD=1
if defined QUICK set DO_FULL_BUILD=

if defined DO_FULL_BUILD echo Full rebuild without Docker cache - changes from repo go into images.
if defined DO_FULL_BUILD echo.

echo Starting services...
if defined DO_FULL_BUILD (
  %COMPOSE% build --no-cache
  %COMPOSE% up -d --force-recreate
) else (
  %COMPOSE% up -d
)

echo.
echo Checking backend health...
set HEALTH_OK=
for /l %%i in (1,1,45) do (
  curl -fsS http://localhost:8000/health >nul 2>&1
  if not errorlevel 1 (
    set HEALTH_OK=1
    goto :health_ok
  )
  timeout /t 2 /nobreak >nul
)
:health_ok
if not defined HEALTH_OK (
  echo Error: backend is not ready at http://localhost:8000/health
  pause
  exit /b 1
)

echo Checking frontend...
set FRONT_OK=
for /l %%i in (1,1,45) do (
  curl -fsS http://localhost:5173 >nul 2>&1
  if not errorlevel 1 (
    set FRONT_OK=1
    goto :front_ok
  )
  timeout /t 2 /nobreak >nul
)
:front_ok
if not defined FRONT_OK (
  echo Error: frontend is not ready at http://localhost:5173
  pause
  exit /b 1
)

echo.
echo Done! Opening http://localhost:5173 in browser...
start http://localhost:5173
echo.
echo Links:
echo   Frontend:  http://localhost:5173
echo   API:       http://localhost:8000
echo   Swagger:   http://localhost:8000/docs
echo   Jupyter:   http://localhost:8888
echo.
echo If npm run dev is using port 5173, the browser shows dev build, not Docker. Stop dev first.
echo.
echo Stop: %COMPOSE% down
pause
