@echo off
REM start_frontend.bat — launch the Flask frontend (Windows)
cd /d "%~dp0"
call "frontend\venv\Scripts\activate.bat"
"frontend\venv\Scripts\flask.exe" --app frontend.app run --host 127.0.0.1 --port 5000
