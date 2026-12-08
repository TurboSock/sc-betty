@echo off
title SC Betty - tests
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest discover -s tests -v
pause
