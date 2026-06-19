@echo off
cd /d "%~dp0"

REM ---------------------------------------------------------------------------
REM Launch the REAL Google Chrome with a debugging port and a dedicated profile,
REM then start the app, which attaches to that Chrome. A user-launched Chrome has
REM no automation fingerprints, so sites like MakeMyTrip treat it as a real user.
REM ---------------------------------------------------------------------------
set "CHROME="
for %%P in (
  "%ProgramFiles%\Google\Chrome\Application\chrome.exe"
  "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
  "%LocalAppData%\Google\Chrome\Application\chrome.exe"
) do if exist %%~P set "CHROME=%%~P"

if not defined CHROME (
  echo.
  echo Google Chrome was not found. Please install Chrome from google.com/chrome
  echo and run this again.
  pause
  exit /b 1
)

echo Opening Chrome (a dedicated window for hotel searches)...
start "" "%CHROME%" --remote-debugging-port=9222 --user-data-dir="%~dp0chrome_profile" --no-first-run --no-default-browser-check about:blank

REM Give Chrome a moment to open the debugging port.
ping -n 4 127.0.0.1 >nul

echo Starting Hotel Checker...
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" app.py
) else if exist ".venv\bin\python.exe" (
  ".venv\bin\python.exe" app.py
) else (
  echo Python environment not found. Please run setup.bat first.
  pause
  exit /b 1
)
if errorlevel 1 pause
