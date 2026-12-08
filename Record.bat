@echo off
title SC Betty - recorder
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo SC Betty is not installed yet. Double-click Install.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -u -m betty record %*
pause
