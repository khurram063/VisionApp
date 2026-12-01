@echo off
rem VisionApp launcher - pass extra args through, e.g. run.bat --target 5
cd /d "%~dp0"
".venv\Scripts\python.exe" main.py %*
