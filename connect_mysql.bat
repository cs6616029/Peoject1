@echo off
title Little Steps V8.01 - MySQL
cd /d "%~dp0"
echo Close Little Steps before continuing.
.venv\Scripts\python.exe connect_mysql.py
pause
