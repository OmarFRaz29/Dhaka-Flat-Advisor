@echo off
REM Windows one-click setup: virtual environment + install + .env + database + seed + RAG ingest + ML model.
REM uv thakle uv diye, na thakle python -m venv + pip diye. Dui bhabei .venv folder-e virtual environment toiri hoy.
setlocal
cd /d "%~dp0"
echo === Dhaka Flat Advisor setup ===

where uv >nul 2>nul
if %errorlevel%==0 (
  echo Using uv ...
  uv sync
  if errorlevel 1 goto :fail
) else (
  echo uv not found - using python venv + pip ...
  if not exist .venv\Scripts\python.exe (
    python -m venv .venv
    if errorlevel 1 goto :fail
  )
  .venv\Scripts\python -m pip install --upgrade pip
  if errorlevel 1 goto :fail
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 goto :fail
)

set PY=.venv\Scripts\python
%PY% -m scripts.init_env
if errorlevel 1 goto :fail
%PY% -m alembic upgrade head
if errorlevel 1 goto :fail
%PY% -m scripts.seed
if errorlevel 1 goto :fail
%PY% -m scripts.ingest
if errorlevel 1 goto :fail
%PY% -m scripts.train_model
if errorlevel 1 goto :fail

echo.
echo Setup done. Now double-click run.bat  (or: .venv\Scripts\python -m uvicorn app.main:app --reload)
pause
exit /b 0

:fail
echo.
echo SETUP FAILED. Read the message above (copy it if you need help).
pause
exit /b 1
