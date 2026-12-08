@echo off
rem SC Betty launcher - opens the SC Betty window.
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo First start: installing SC Betty. This takes a minute...
  call Install.bat
)
if not exist ".venv\Scripts\pythonw.exe" (
  echo Install did not finish - see the messages above.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m betty ui
