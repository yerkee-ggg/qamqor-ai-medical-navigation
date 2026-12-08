@echo off
setlocal
cd /d "%~dp0"
title Qamqor AI
if not exist "main.py" (
  echo ERROR: main.py was not found in this folder.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment not found. Run setup_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe main.py
if errorlevel 1 (
  echo.
  echo The application closed with an error. Take a screenshot of this window.
  pause
)
