@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "VENV_PYTHON=%~dp0backend\.venv\Scripts\python.exe"

if not exist "%VENV_PYTHON%" (
  echo [ERROR] backend\.venv not found. Create and install dependencies first:
  echo         cd backend
  echo         uv venv
  echo         uv pip install -r ..\requirements.txt
  pause
  exit /b 1
)

echo Starting iNav backend at http://127.0.0.1:8000 ...
echo API docs: http://127.0.0.1:8000/docs
echo.
"%VENV_PYTHON%" -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

echo.
echo Backend stopped.
pause
