@echo off
chcp 65001 >nul
title Video Deduper

cd /d "%~dp0"

echo [SETUP] Stopping any running instances...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8766') do taskkill /f /pid %%a >nul 2>&1

rem Check for venv
if not exist ".venv\Scripts\python.exe" (
    echo [SETUP] Creating virtual environment...
    uv venv --python 3.12
    uv pip install -r requirements.txt
)

rem Build frontend if not built
if not exist "frontend\dist\index.html" (
    echo [SETUP] Building frontend...
    cd frontend
    if not exist "node_modules" call npm install --silent
    call npm run build
    cd ..
)

echo.
echo =====================================
echo   Video Deduper - Svelte Edition
echo =====================================
echo   http://127.0.0.1:8766
echo =====================================
echo.

start msedge --app=http://127.0.0.1:8766
.venv\Scripts\python backend\main.py
