@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0PixelFighterStudio.exe" (
  echo PixelFighterStudio.exe is not in this folder.
  echo Download and extract the PixelFighterStudio-Windows ZIP built by GitHub Actions.
  echo The Windows player ZIP includes the game and does not need Python or package installs.
  pause
  exit /b 1
)
start "Pixel Fighter Studio" "%~dp0PixelFighterStudio.exe"
