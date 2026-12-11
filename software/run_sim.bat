@echo off
rem Cocktail Machine simulator on Windows (no hardware needed).
rem   run_sim.bat                  simulated Octopus
rem   run_sim.bat --octopus COM5   hybrid: REAL Octopus over USB, everything else simulated
rem   set SPEED=10 before running to simulate 10x faster
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
  echo Python 3 was not found. Install Python 3.10+ from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in the installer.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment .venv ...
  %PY% -m venv .venv || (echo Could not create the venv. & pause & exit /b 1)
)
if not exist ".venv\.deps-ok" (
  echo Installing requirements (first run only) ...
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements-dev.txt || (echo pip install failed. & pause & exit /b 1)
  echo ok> ".venv\.deps-ok"
)
if not defined SPEED set "SPEED=1"
set "COCKTAIL_OPEN_BROWSER=1"
".venv\Scripts\python.exe" -m cocktail --sim --speed %SPEED% %*
echo.
echo Simulator stopped.
pause
