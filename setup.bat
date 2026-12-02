@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe ( .venv\Scripts\python.exe setup_cli.py ) else ( python setup_cli.py )
pause
