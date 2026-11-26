@echo off
title SCG Production Monitoring

cd /d "%~dp0"

echo ====================================
echo   SCG Production Monitoring
echo ====================================

echo.
echo [1/3] Starting Docker services...
start "SCG Backend" cmd /k "cd /d %~dp0 && docker compose up"

echo.
echo [2/3] Waiting for backend...
timeout /t 10 /nobreak >nul

echo.
echo [3/3] Starting Machine Simulator...
start "SCG Simulator" cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe simulator\simulator.py"

echo.
echo Opening Dashboard...
timeout /t 3 /nobreak >nul
start http://localhost:8000

echo.
echo SCG Production Monitoring started.
pause