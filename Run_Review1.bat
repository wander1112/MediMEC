@echo off
cd /d "%~dp0"
python -B r1.py && start "" "web\index.html"
pause
