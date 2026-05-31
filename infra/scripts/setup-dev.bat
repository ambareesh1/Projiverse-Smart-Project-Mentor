@echo off
REM Bootstrap local development on Windows (PowerShell/CMD)

set ROOT=%~dp0..\..
cd /d "%ROOT%"

echo ==^> Copying environment files...
if not exist apps\web\.env.local copy apps\web\.env.example apps\web\.env.local
if not exist apps\api\.env copy apps\api\.env.example apps\api\.env

echo ==^> Installing Node dependencies...
call npm install

echo ==^> Setting up Python virtual environment...
cd apps\api
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
pip install -e ".[dev]"
cd ..\..

echo ==^> Starting Docker infrastructure...
docker compose up -d

echo.
echo Done. Run in separate terminals:
echo   cd apps\api ^&^& .venv\Scripts\activate ^&^& uvicorn app.main:app --reload
echo   cd apps\web ^&^& npm run dev
