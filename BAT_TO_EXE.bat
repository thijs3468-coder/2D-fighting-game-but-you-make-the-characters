@echo off
setlocal
cd /d "%~dp0"
title BAT to EXE converter

rem Usage: double-click to convert run_game.bat into "run_game.exe".
rem        Or drag any other .bat file onto this file to convert that one instead.
set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=run_game.bat"

set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python was not found. Install Python 3.10+ from python.org ^(tick "Add python.exe to PATH"^).
  pause
  exit /b 1
)

echo Installing the converter ^(PyInstaller^) - internet needed the first time only...
%PY% -m pip install --quiet --upgrade pyinstaller
if errorlevel 1 ( echo Could not install PyInstaller. & pause & exit /b 1 )

%PY% tools\bat2exe.py "%TARGET%"
if errorlevel 1 ( echo Conversion failed. & pause & exit /b 1 )

echo.
echo Done. Put the .exe in the same folder as main.py ^(it starts the batch script from there^).
pause
