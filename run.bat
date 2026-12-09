@echo off
REM Server chalu: http://127.0.0.1:8000/app/  (UI)   http://127.0.0.1:8000/docs  (Swagger)
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup.bat first.
  pause
  exit /b 1
)
if not exist .env (
  echo .env is missing. Run setup.bat first.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8000/app/ in your browser. Press Ctrl+C to stop.
.venv\Scripts\python -m uvicorn app.main:app --reload
