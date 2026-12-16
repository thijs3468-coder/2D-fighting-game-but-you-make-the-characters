@echo off
setlocal
cd /d "%~dp0"
title Build PixelFighterStudio.exe

rem Builds ONE self-contained PixelFighterStudio.exe (Python NOT needed to run it).
rem Keep the bundled "data" folder next to the .exe for starter assets. Player saves live in %LOCALAPPDATA%\PixelFighterStudio.

set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python was not found. Install Python 3.10+ from python.org ^(tick "Add python.exe to PATH"^).
  pause
  exit /b 1
)

echo Installing build tools - internet needed the first time only...
%PY% -m pip install --quiet --upgrade -r requirements.txt pyinstaller
if errorlevel 1 ( echo Install failed. & pause & exit /b 1 )

%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name PixelFighterStudio ^
  --collect-all pygame --collect-all numpy --hidden-import pygame._sdl2.controller main.py
if errorlevel 1 ( echo Build failed. & pause & exit /b 1 )

copy /y "dist\PixelFighterStudio.exe" "PixelFighterStudio.exe" >nul
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q PixelFighterStudio.spec 2>nul

echo.
echo Done: PixelFighterStudio.exe is ready in this folder.
pause
