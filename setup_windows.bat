@echo off
setlocal
cd /d "%~dp0"
title Qamqor AI Setup

if not exist "main.py" (
  echo ERROR: main.py was not found in this folder.
  echo Extract the archive so main.py and requirements.txt are in the same folder.
  pause
  exit /b 1
)
if not exist "requirements.txt" (
  echo ERROR: requirements.txt was not found in this folder.
  pause
  exit /b 1
)

for /f %%L in ('powershell -NoProfile -Command "(Get-Location).Path.Length"') do set "PATH_LENGTH=%%L"
if defined PATH_LENGTH if %PATH_LENGTH% GTR 80 (
  echo ERROR: The project path is too long.
  echo Please extract this project directly to C:\QamqorAI
  pause
  exit /b 1
)

where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python Launcher was not found. Install Python 3.11 or 3.12.
  pause
  exit /b 1
)

if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -c "import PySide6" >nul 2>nul
  if errorlevel 1 (
    echo Removing incomplete virtual environment...
    rmdir /s /q .venv
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -m venv .venv
  if errorlevel 1 goto error
)

echo Upgrading pip...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto error

echo Installing project packages...
.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
if errorlevel 1 goto error

if not exist ".env" if exist ".env.example" copy ".env.example" ".env" >nul
if not exist "data\documents" mkdir "data\documents"

echo.
echo Setup completed successfully.
echo Copy your existing .env file here if you need your PostgreSQL settings.
echo Then run run_windows.bat.
pause
exit /b 0

:error
echo.
echo SETUP FAILED. Check the Python version, internet connection, and folder path.
echo If a long-path error appears, use C:\QamqorAI.
pause
exit /b 1
