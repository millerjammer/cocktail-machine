@echo off
rem Run the cocktail machine test suite on Windows (simulation only; no Pi libraries needed).
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
  echo Python 3 was not found. Install Python 3.10+ from https://www.python.org/downloads/
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment .venv ...
  %PY% -m venv .venv || (echo Could not create the venv. & pause & exit /b 1)
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements-dev.txt || (echo pip install failed. & pause & exit /b 1)
set "COCKTAIL_SIM=1"
".venv\Scripts\python.exe" -m pytest -v tests %*
echo.
pause
