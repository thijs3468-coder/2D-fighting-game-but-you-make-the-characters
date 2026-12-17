PIXEL FIGHTER STUDIO

See README.md for the full guide, the built-in tutorial outline, Windows no-install
package instructions, and GitHub Actions setup.

Players: download the PixelFighterStudio-Windows ZIP from the repository's latest
successful GitHub Actions run (Artifacts) or from its GitHub Release. Extract it and
double-click run_game.bat (or PixelFighterStudio.exe). The player package includes the
executable and data folder; Python and separate library downloads are not needed.

Developers: run_game.bat also starts main.py from source when Python and the packages
in requirements.txt are already installed. DEV_RUN_GAME.bat is the developer launcher.
BUILD_STANDALONE_EXE.bat builds a standalone Windows executable on Windows.

CONTROLLER-ONLY USE
The controller can navigate every menu and editor control. On-screen text entry and
the in-game file browser handle fighter names, values, imports and exports. A physical
mouse or keyboard is optional. Controller input is polled through both SDL and raw
Windows joystick/HID paths, and menu focus has a sequential fallback for unusual layouts.
Fullscreen switching uses a safer fixed-size window mode with a graphics-driver fallback.
Saving a fighter
replaces its complete old folder, including obsolete animation frame images.

FIGHTER SAVE LOCATION
New fighters are stored in data\characters beside the sample fighters. If Windows
protects the game folder, the game uses %LOCALAPPDATA%\PixelFighterStudio\data\characters.
Old fighter saves are migrated from the previous version on first launch.
