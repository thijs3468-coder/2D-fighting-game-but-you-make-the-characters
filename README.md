# Pixel Fighter Studio

A pixel-art fighting game and character-creation studio made with Python, Pygame CE, and NumPy. It includes a built-in English/Dutch tutorial, a frame-by-frame character editor, CPU fights, training, local multiplayer, and controller support.

## Play on Windows (no Python installation needed)

The ready-to-play Windows package is built by GitHub Actions. It contains the game executable and the `data` folder, so players do not need to install Python, Pygame, or any other library.

1. Open this repository on GitHub and select **Actions**.
2. Open the latest successful **Build Windows release** run.
3. Under **Artifacts**, download `PixelFighterStudio-Windows`.
4. Extract the ZIP and double-click `run_game.bat` (or `PixelFighterStudio.exe`).

When a version tag such as `v1.0.0` is pushed, the workflow also attaches the Windows ZIP to the GitHub Release.

> This source ZIP does not contain a precompiled Windows `.exe`. The included GitHub Actions workflow builds the real Windows executable on a Windows runner. The resulting ZIP is the one-download, no-install player package.

## Put the project on GitHub

1. Create a new empty repository on GitHub.
2. Extract this project ZIP.
3. Upload the **contents** of the `PixelFighterStudio` folder to the repository root. Make sure the `.github` folder is included.
4. Commit the files to the `main` branch.
5. GitHub Actions will automatically build the Windows package. Download it from the workflow run's **Artifacts** section.

To publish a release, create and push a version tag, for example:

```bash
git tag v1.0.0
git push origin v1.0.0
```

The workflow will create a GitHub Release and attach `PixelFighterStudio-Windows.zip`.

## Run from source (developers only)

The source version requires Python 3.10 or newer and the libraries in `requirements.txt`.

- Windows: double-click `run_game.bat`. It starts the standalone EXE if present; in a source checkout it starts `main.py` when Python and the requirements are already installed. `DEV_RUN_GAME.bat` remains available for developers.
- Other platforms: run `python -m pip install -r requirements.txt`, then `python main.py`.

To build a Windows executable locally, use `BUILD_STANDALONE_EXE.bat` on a Windows machine with Python installed. The GitHub Actions workflow does this automatically, so players do not need these developer tools.

## What is included

- 1 vs 1, 2 vs 2 and 3 vs 3 local fights.
- Easy, Normal and Hard CPU opponents.
- Training mode with a dummy, hitboxes and combo statistics.
- Full controller navigation in every in-game screen, including the character editor, virtual keyboard, and in-game file browser. A mouse or keyboard is optional, not required.
- Hot-pluggable Xbox/PlayStation/Switch-style game-controller support, with two-controller local fights.
- Pixel-art character creation with animation frames, hitboxes and projectiles.
- Character library with full `.pfschar` character import/export, frame-level PNG import/export, backgrounds, fullscreen and English/Dutch UI.
- A seven-page tutorial available from the main menu.

## Controls

| Action | Player 1 | Player 2 |
|---|---|---|
| Move | A / D | Left / Right arrows |
| Jump | W | Up arrow |
| Crouch | S | Down arrow |
| Block | R | Right Shift |
| Attack 1 / 2 / 3 | F / G / H | , / . / / |
| Swap fighter in team modes | T | Right Ctrl |
| Pause / back | Esc | Esc |
| Toggle fullscreen | F11 | F11 |

For gamepads: left stick, right stick, or D-pad moves; A selects; X advances to the next menu control; Y moves to the previous control; B goes back; Start pauses. This X/Y focus fallback means you can navigate menus even if Windows does not report your controller's D-pad or stick axes correctly. In fights, X/Y/B are attacks as usual. The first connected controller is Player 1; the second is Player 2. Controllers can be plugged in or removed while the game is running. The input layer reads SDL mapped controller state, raw joystick buttons, every POV hat, and several common DirectInput stick-axis layouts. It avoids reopening active joystick handles during periodic hot-plug checks.

Every menu, dialog and file-browser control can be reached with the D-pad or either stick, and also by pressing X to advance or Y to move back through the controls; A activates and B returns. The character editor starts in UI mode: left stick/D-pad navigate editor controls, A activates, X/Y move focus. Choose the visible Draw Mode control (or press L3) to switch to drawing mode; stick/D-pad then move a virtual cursor and A draws/selects. Press X or L3 to return to UI mode. Y redoes, and visible Undo/Redo buttons are also available. LB/RB change frames, Start previews, LT/RT change brush size, R3 zooms, View/Back clears a hitbox, and the right stick pans the canvas. Names and values use an on-screen keyboard, while importing/exporting uses an in-game file browser. These workflows do not open Windows dialogs and do not require a physical keyboard or mouse. Toggle fullscreen from Settings, the fight pause menu, or the editor's top-right control. Windowed and fullscreen modes keep the same 1280×720 logical canvas; display switching avoids the fragile `SCALED | RESIZABLE` combination and has a non-scaled fallback for incompatible graphics drivers.

## Character editor quick start

1. Choose **New Character**, enter a name and a canvas size such as `32x48`.
2. Draw facing right, with the feet at the bottom of the canvas.
3. Draw the `Idle` frame and press **Save**.
4. Select `Walk`, `Jump`, `Crouch`, `Block`, `Hurt`, `KO`, `Win`, and `Attack 1-3` to draw the rest.
5. Use **+ Frame** to add frames, **Duplicate** to copy one, and **Play** to preview an animation.
6. On attack frames, choose **Hitbox** and drag a red box over the part that should hit.
7. For projectile attacks, draw the matching `Projectile 1-3` animation and enable the projectile spawn option on the attack frame.
8. Test moves in **Training** and adjust them as needed.

To transfer a complete fighter, use **Export** on its Library row to create a `.pfschar` file. On another copy of the game, choose **Import Character** from the main menu. The editor's own Import/Export buttons are for individual animation-frame images and sprite strips, not complete character files.

Fighters, backgrounds, settings and controller bindings are stored together in the game's `data` folder. New fighters are saved in `data/characters`, next to the included sample fighters. On Windows, when the game folder is writable, this is the `data\characters` folder beside `PixelFighterStudio.exe` (or beside `main.py` in the source project). If the game is launched from a protected location such as `Program Files`, the game uses `%LOCALAPPDATA%\PixelFighterStudio\data\characters` instead, keeping the same `data/characters` layout without an Access denied error.

The first launch after this update copies any old saves from `%LOCALAPPDATA%\PixelFighterStudio\characters` into the game's `data/characters` folder. Existing saved fighters take priority over bundled sample fighters with the same name. Saving a fighter replaces that fighter's complete folder, including old frames and metadata, so removed or renamed animation frames do not remain. Back up `data/characters` to keep custom fighters safe.

## Repository layout

```text
.github/workflows/build-windows.yml   # builds the Windows player ZIP
main.py                               # game entry point
common.py, fight.py, editor.py        # game and editor systems
storage.py                            # portable data-folder selection and save migration
gamepad_dialogs.py                    # controller-operated keyboard and file browser
ai.py, inputs.py, i18n.py              # CPU, controls and translations
data/characters/                       # included sample fighters
requirements.txt                       # source/developer dependencies
```
