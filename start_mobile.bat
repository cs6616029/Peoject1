@echo off
title Little Steps V8_01
echo Little Steps V8_01
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup.bat first.
  pause
  exit /b 1
)
echo Stop start.bat before starting this demo. Connect PC and phone to trusted private Wi-Fi.
ipconfig
.venv\Scripts\python.exe start_mobile.py
pause
