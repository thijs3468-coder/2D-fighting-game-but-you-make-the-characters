@echo off
setlocal
cd /d "%~dp0"
title Pixel Fighter Studio

rem Player download: launch the standalone EXE when it is present.
if exist "%~dp0PixelFighterStudio.exe" (
  "%~dp0PixelFighterStudio.exe"
  if errorlevel 1 (
    echo.
    echo Pixel Fighter Studio closed with an error.
    pause
  )
  exit /b
)

rem Source download: use an existing local Python environment without installing anything.
set "PYTHON_EXE="
set "PYTHON_CMD="
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not defined PYTHON_EXE (
  where py >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=py -3"
)
if not defined PYTHON_EXE if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_EXE if not defined PYTHON_CMD (
  echo PixelFighterStudio.exe is not in this source folder and Python was not found.
  echo.
  echo To play without installing Python or libraries:
  echo 1. Upload this project to GitHub, including the .github folder.
  echo 2. Open Actions and download the PixelFighterStudio-Windows artifact.
  echo 3. Extract that player ZIP and run this same run_game.bat file.
  echo.
  echo The GitHub player ZIP includes the standalone Windows game.
  pause
  exit /b 1
)

if defined PYTHON_EXE (
  "%PYTHON_EXE%" -c "import pygame, numpy" >nul 2>nul
) else (
  %PYTHON_CMD% -c "import pygame, numpy" >nul 2>nul
)
if errorlevel 1 goto MissingPackages

if defined PYTHON_EXE (
  "%PYTHON_EXE%" "%~dp0main.py"
) else (
  %PYTHON_CMD% "%~dp0main.py"
)
if errorlevel 1 (
  echo.
  echo Pixel Fighter Studio could not start or closed with an error.
  pause
  exit /b 1
)
exit /b 0

:MissingPackages
echo Python was found, but this source copy is missing pygame-ce or numpy.
echo.
echo This launcher does not download or install packages automatically.
echo For a no-install player version, use the PixelFighterStudio-Windows ZIP
echo produced by GitHub Actions. Developers can install requirements.txt first.
pause
exit /b 1
