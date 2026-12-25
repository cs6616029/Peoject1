@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist ".venv\Scripts\python.exe" goto install
if not exist ".env" goto install
goto connect
:install
call setup.bat
if errorlevel 1 exit /b 1
:connect
.venv\Scripts\python.exe -X utf8 configure_gemini.py
if errorlevel 1 goto failed
call start.bat
exit /b
:failed
echo Check your key, model, network and quota. Run START_GEMINI.bat again.
pause
exit /b 1
