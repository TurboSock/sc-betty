@echo off
title SC Betty - update ships
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo SC Betty is not installed yet. Double-click Install.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -u -m betty update-ships
pause
