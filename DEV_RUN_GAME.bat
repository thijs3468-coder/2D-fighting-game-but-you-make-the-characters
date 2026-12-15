@echo off
setlocal
cd /d "%~dp0"
title Pixel Fighter Studio - Source Launcher

set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python 3.10+ was not found.
  echo For a no-install player version, download the PixelFighterStudio-Windows ZIP from GitHub Actions.
  pause
  exit /b 1
)

%PY% -c "import pygame, numpy" >nul 2>nul
if errorlevel 1 (
  echo Source dependencies are missing.
  echo Run: %PY% -m pip install -r requirements.txt
  echo Or download the ready-to-play Windows ZIP from GitHub Actions.
  pause
  exit /b 1
)
%PY% main.py
if errorlevel 1 pause
