@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" setup_local_postgres.py
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" server.py --port 8501
