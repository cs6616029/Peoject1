@echo off
title Little Steps V8_01
echo Little Steps V8_01
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3.12 -m venv .venv
  if errorlevel 1 py -3 -m venv .venv
) else (
  python -m venv .venv
)
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe configure.py
if errorlevel 1 goto fail
echo Setup complete. Run start.bat
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.12 and try again.
pause
exit /b 1
