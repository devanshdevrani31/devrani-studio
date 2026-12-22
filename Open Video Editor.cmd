@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please set up Studio using README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" studio.py --port 8789 --cut
if errorlevel 1 pause
