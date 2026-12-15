# Pixel Fighter Studio

A Python-based 2D pixel-art fighting game and character animation editor. Create fighters frame by frame, assign hitboxes to attacks, and use your fighters in local matches against another player or the CPU.

## Features

- **Character editor:** draw pixel-art animation frames with pencil, eraser, fill, picker, line, rectangle, ellipse, and hitbox tools.
- **Animation sets:** idle, walk, jump, crouch, block, hurt, knockout, win, three attacks, and three projectile animations.
- **Combat editor tools:** add and reorder animation frames, set frame timing, and define attack hitboxes and projectile spawn frames.
- **Fight modes:** VS CPU (Easy / Normal / Hard), Training, 1 vs 1, 2 vs 2, and 3 vs 3.
- **Controller support:** SDL game controllers, including common Xbox, PlayStation, and Switch Pro controllers.
- **Keyboard and mouse:** keyboard controls for both players and mouse-based menus/editor tools.
- **Fullscreen:** press `F11` while in the game.
- **Languages:** English and Dutch.
- **Custom content:** import background images and keep created fighters in the `data/characters` folder.
- **Windows helpers:** included batch files to launch the game or build a standalone executable.

## Requirements

- Windows 10/11 recommended.
- Python **3.10 or newer**.
- `pip` (included with standard Python installations).

The game uses `pygame-ce` and `numpy`. Tkinter is also used for native file and dialog windows; it is included with most standard Windows Python installations.

## Run on Windows

### Option 1: quick start

1. Download and extract this repository.
2. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). During installation, enable **Add python.exe to PATH**.
3. Double-click `run_game.bat`.

The launcher installs the Python dependencies from `requirements.txt` and starts the game. An internet connection is needed the first time dependencies are installed.

### Option 2: run from a terminal

Open PowerShell or Command Prompt in the project folder and run:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

### macOS / Linux

The Python entry point can also be run on systems with a working Pygame display environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

The included `.bat` launch and build scripts are Windows-specific.

## Controls

### Menus

| Input | Action |
|---|---|
| Arrow keys / WASD | Navigate |
| Enter | Select |
| Escape | Back |
| Mouse | Click menu items |
| Controller D-pad / left stick | Navigate |
| Controller A / bottom face button | Select |
| Controller B / right face button | Back |
| Start | Pause during a fight |

### Fighting — Player 1

| Key | Action |
|---|---|
| A / D | Move left / right |
| W | Jump |
| S | Crouch |
| R | Block |
| F / G / H | Attacks 1 / 2 / 3 |
| T | Switch team fighter |

### Fighting — Player 2

| Key | Action |
|---|---|
| Left / Right arrows | Move |
| Up arrow | Jump |
| Down arrow | Crouch |
| Right Shift | Block |
| `,` / `.` / `/` | Attacks 1 / 2 / 3 |
| Right Ctrl | Switch team fighter |

### Controller

- Left stick or D-pad: move; up jumps and down crouches.
- A / bottom face button: jump.
- X, Y, B: attacks 1, 2, and 3.
- LB or LT: block.
- RB or RT: switch team fighter.
- Controller 1 controls Player 1; controller 2 controls Player 2. In CPU modes, Player 1 can use any connected controller.

Keyboard bindings are stored in `data/controls.json` after the first launch. Plug in a controller at any time. The character editor is designed for mouse and keyboard input.

## Create a character

1. Choose **New Character** from the main menu.
2. Enter a name and a canvas size, such as `32x48`.
3. Draw the character facing right, with the feet at the bottom of the canvas.
4. Create at least one **Idle** frame, then save with the Save button or `Ctrl+S`.
5. Select an animation (for example, Walk or Attack 1), add frames, and draw each frame.
6. For attacks, use the Hitbox tool to define the area that can hit an opponent. Right-click a hitbox to erase it.
7. For projectile attacks, draw the matching Projectile animation and enable the projectile-spawn option on the appropriate attack frame.

The editor can export the currently selected drawing frame as a PNG image. Character data and animation frames are stored together under `data/characters/<character-name>/`.

## Add backgrounds and preserve your content

- Place or import background images in `data/backgrounds/`. Supported image formats include PNG, JPG, JPEG, BMP, GIF, and WEBP.
- Your characters are stored in `data/characters/`.
- Settings are stored in `data/settings.json` and keyboard bindings in `data/controls.json`.

Back up the `data` folder to preserve your fighters, backgrounds, and settings. Do not delete the sample fighters unless you no longer want them.

## Build a Windows executable

### Standalone game executable

Double-click `BUILD_STANDALONE_EXE.bat`. It installs PyInstaller and builds `PixelFighterStudio.exe` in the project folder. Internet access is needed during the build to install the build tool. Python is not required on the computer that later runs the standalone executable.

Keep the `data` folder next to `PixelFighterStudio.exe`; the game stores user content there.

### Convert a batch launcher to an EXE

Double-click `BAT_TO_EXE.bat` to wrap `run_game.bat` in an executable launcher. This does **not** bundle Python or the game dependencies: Python still needs to be installed on the target computer.

## Project layout

```text
PixelFighterStudio/
├── main.py                   # Main menu and application loop
├── editor.py                 # Pixel-art character/animation editor
├── fight.py                  # Match logic and rendering
├── ai.py                     # CPU opponent and training dummy logic
├── inputs.py                 # Keyboard and controller input
├── common.py                 # Shared utilities, data loading, UI helpers
├── i18n.py                   # English and Dutch text
├── requirements.txt          # Python dependencies
├── run_game.bat              # Windows quick launcher
├── BUILD_STANDALONE_EXE.bat  # Build a standalone Windows executable
├── BAT_TO_EXE.bat            # Convert a batch launcher to an EXE
├── tools/                    # Build helper tools
└── data/
    ├── characters/           # Sample and user-created fighters
    └── backgrounds/          # Background images
```

## Development checks

The repository includes a GitHub Actions workflow that checks Python syntax on pushes and pull requests. To run the same check locally:

```bash
python -m compileall -q .
```

There is currently no automated gameplay test suite. Please test gameplay, input devices, and editor interactions manually after changing those areas.

## Contributing

Bug reports and improvements are welcome. When reporting a problem, include your operating system, Python version, steps to reproduce it, and any traceback or error message. Avoid uploading personal character files or other private content unless they are needed to reproduce the issue.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution workflow.

## Language

A Dutch readme is included as [`LEESMIJ_NL.txt`](LEESMIJ_NL.txt). The game itself can switch between English and Nederlands in **Settings → Language**.

## Publish this project on GitHub

1. Create a new, empty repository on [GitHub](https://github.com/new), for example `PixelFighterStudio`.
2. Extract this project ZIP and open a terminal in the extracted `PixelFighterStudio` folder.
3. Set the remote URL below to the repository URL shown by GitHub, then run:

   ```bash
   git init
   git add .
   git commit -m "Initial Pixel Fighter Studio project"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/PixelFighterStudio.git
   git push -u origin main
   ```

Replace `YOUR-USERNAME` with your GitHub username. The `.github/workflows/python-check.yml` workflow will run automatically on pushes and pull requests.
