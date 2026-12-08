@echo off
title SC Betty - live callouts
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo SC Betty is not installed yet. Double-click Install.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -u -m betty run %*
pause
