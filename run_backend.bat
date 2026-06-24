@echo off
title HiveMind Backend + Databases
cd /d "%~dp0"

echo 🐳 Starting Docker Databases (Postgres, Redis, Qdrant)...
docker-compose up -d
if %ERRORLEVEL% neq 0 (
    echo [WARNING] Failed to start Docker. Falling back to SQLite/In-memory simulation.
)

echo.
echo 🚀 Starting FastAPI Backend Server on http://localhost:8000...
echo.
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
pause
