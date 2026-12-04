@echo off
chcp 65001 >nul
cd /d "%~dp0frontend"

if not exist "node_modules" (
  echo Installing frontend dependencies ...
  call npm install
  if errorlevel 1 (
    echo [ERROR] npm install failed.
    pause
    exit /b 1
  )
)

echo Starting iNav frontend at http://127.0.0.1:5173 ...
echo.
call npm run dev

echo.
echo Frontend stopped.
pause
