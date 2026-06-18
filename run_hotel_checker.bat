@echo off
cd /d "%~dp0"
REM Use the venv's Python directly (works whether the venv has Scripts\ or bin\).
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" app.py
) else if exist ".venv\bin\python.exe" (
  ".venv\bin\python.exe" app.py
) else (
  echo.
  echo Python environment not found. Please run setup.bat first.
  pause
  exit /b 1
)
if errorlevel 1 pause
