@echo off
REM start_backend.bat — launch the FastAPI backend (Windows)
cd /d "%~dp0"
call "backend\venv\Scripts\activate.bat"
"backend\venv\Scripts\uvicorn.exe" backend.main:app --reload --host 127.0.0.1 --port 8000
