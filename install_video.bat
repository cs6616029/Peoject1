@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call setup.bat
.venv\Scripts\python.exe -m pip install "imageio-ffmpeg>=0.5,<1"
if errorlevel 1 (pause & exit /b 1)
call start.bat
