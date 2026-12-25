# Marble Masters

Marble Masters is a Windows-first marble solitaire game built with Python and
Pygame-ce. The current playable build contains the English Classic 33-hole
board, mouse selection and movement, undo, restart, hints, solution playback,
pause, timer, move and marble counters, and move-efficiency star targets.
Hints are limited to 10 per board attempt and reset when the level is restarted.

## Requirements

- Windows 10 or 11
- Python 3.12 or newer
- Pygame-ce 2.5.8 (pinned in `requirements.txt`)

## Setup

Run these commands from the project directory in a VS Code terminal:

On Windows, the recommended setup is:

```powershell
.\setup.ps1
```

The script creates or uses `.venv`, upgrades pip, installs `requirements.txt`,
checks Pygame-ce 2.5.8, and runs project diagnostics. You can also use the
manual setup below:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe main.py
```

Or launch with `run_game.bat` after setup. Press **Esc** to close the window.
The window can be resized; the logical 1280 × 800 layout scales proportionally.

## Firebase account sync

For Google and email accounts, create a Firebase web app and enable Google and
Email/Password authentication. Copy the generated web configuration into
`web/firebase-config.js`. Firestore requires a `players/{uid}` document for
progress data. Without credentials, the game still supports a fully local Guest
profile and per-device progress.

## Play in a browser

The browser version is a standalone, responsive website with no npm packages
or external assets. It includes the playable English Classic board, verified
solution playback, worker-based solving for alternate positions, 10 hints per
attempt, undo, sound controls, and saved best results.

Start the local website from the project directory:

```powershell
.\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1 --directory web
```

Then open <http://127.0.0.1:8000/>. Or double-click `run_web.bat`; it starts
the local server and opens the page in your default browser. Stop the server
with **Ctrl+C** in its terminal.

## Headless smoke test

```powershell
.\.venv\Scripts\python.exe main.py --headless
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Windows batch launchers are also available for tests and diagnostics:

```powershell
.\run_tests.bat
.\diagnostics.bat
```

The headless mode renders one frame without creating a game window.

## Project layout

- `engine/` — board geometry, rules, and game state
- `generator/` — seeded reverse puzzle generation
- `solver/` — search and solution verification
- `interface/` — Pygame application and screens
- `web/` — standalone browser game (`index.html`, `styles.css`, and JavaScript)
- `systems/` — persistence, progression, settings, and audio
- `assets/` — original and procedural visual/audio assets
- `data/` — campaign definitions and player data
- `tests/` — automated tests
- `tools/` — development and release utilities

## Assets and roadmap

The initial shell uses original procedural drawing and system fonts; it requires
no external art or audio files. Later milestones will add board rules, solver
and generator validation, campaign content, progression, accessibility,
settings, audio, and Windows packaging. The campaign will only be described as
verified once its levels pass the independent solver checks.
