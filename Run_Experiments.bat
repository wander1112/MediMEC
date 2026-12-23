@echo off
cd /d "%~dp0"
python -B lab.py
if errorlevel 1 goto failed
start "" "%~dp0web\index.html"
:failed
pause
