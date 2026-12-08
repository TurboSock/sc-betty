@echo off
title SC Betty - install
cd /d "%~dp0"
echo Creating SC Betty's private Python environment (.venv)...
py -3.11 -m venv .venv || (echo Python 3.11 not found. Install it from python.org first. & pause & exit /b 1)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || (echo Install failed. & pause & exit /b 1)
echo.
echo Installed. Next: read README.md, part 2 (switch telemetry on).
pause
