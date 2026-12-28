@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please run the installation script first.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8765 after the server is ready.
".venv\Scripts\python.exe" server.py
pause
