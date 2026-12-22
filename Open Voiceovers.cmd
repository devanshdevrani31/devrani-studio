@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please set up Studio using README.md first.
  pause
  exit /b 1
)
if not exist "renders\Instagram\index.html" (
  echo Run the voiceover setup from README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" studio.py --review
if errorlevel 1 pause
