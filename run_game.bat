@echo off
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python was not found. Install Python 3.10+ from python.org ^(tick "Add python.exe to PATH"^).
  pause
  exit /b 1
)
%PY% -m pip install --quiet -r requirements.txt
%PY% main.py
if errorlevel 1 pause
