@echo off
title SC Betty - extract schema
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo SC Betty is not installed yet. Double-click Install.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -u -m betty extract-schema %*
pause
