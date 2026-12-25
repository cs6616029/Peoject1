@echo off
chcp 65001 >nul
title Little Steps - Gemini API Setup
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -X utf8 configure_gemini.py
if errorlevel 1 (
  pause
  exit /b 1
)
echo Restart start.bat (or start_mobile.bat) after configuration.
pause
