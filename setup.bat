@echo off
echo ============================================
echo  Hotel Checker - one-time setup
echo ============================================
cd /d "%~dp0"
setlocal enabledelayedexpansion

REM ---------------------------------------------------------------------------
REM Find a STANDARD python.org Python. The MSYS2 Python (C:\msys64\...) cannot
REM run Playwright, so we must avoid it. Prefer the py launcher, then a
REM python.org install under %LOCALAPPDATA%\Programs\Python.
REM ---------------------------------------------------------------------------
set "PYEXE="

where py >nul 2>nul
if %errorlevel%==0 set "PYEXE=py"

if not defined PYEXE (
  for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" set "PYEXE=%%D\python.exe"
  )
)

if not defined PYEXE (
  echo.
  echo Could not find a standard Python. Install Python 3.11+ from python.org
  echo (tick "Add Python to PATH" during install), then run setup.bat again.
  pause
  exit /b 1
)

echo.
echo Using Python: %PYEXE%

echo.
echo [1/3] Creating a private Python environment...
%PYEXE% -m venv .venv
if not exist ".venv\Scripts\python.exe" (
  echo ERROR: Failed to create the Python environment.
  pause
  exit /b 1
)

echo.
echo [2/3] Installing required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo.
echo [3/3] Installing the browser used for searching...
".venv\Scripts\python.exe" -m playwright install chromium

echo.
echo Setup complete! You can now double-click run_hotel_checker.bat
pause
