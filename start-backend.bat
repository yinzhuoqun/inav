@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".pylibs" (
  echo [ERROR] .pylibs not found. Install dependencies first:
  echo         pip install -r requirements.txt --target .pylibs
  pause
  exit /b 1
)

set "PYTHONPATH=%~dp0.pylibs"

echo Starting iNav backend at http://127.0.0.1:8000 ...
echo API docs: http://127.0.0.1:8000/docs
echo.
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

echo.
echo Backend stopped.
pause
