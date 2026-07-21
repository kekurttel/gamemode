# GameMode for KDE Plasma

> **One-key escape from desktop distractions. Toggle game mode on KDE Plasma Wayland with a single keystroke.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![KDE Plasma](https://img.shields.io/badge/KDE%20Plasma-6.x-blue)
![Wayland](https://img.shields.io/badge/Wayland-ready-green)

GameMode instantly disables global keyboard shortcuts and compositing effects so you can game, stream, or go fullscreen without accidental pop-ups, lag, or interruptions. Press your toggle key — done.

---

## Features

- **One-button toggle** — default `F12` to enable/disable
- **Full shortcut lockdown** — blocks all KDE global shortcuts via `blockGlobalShortcuts()` (no more accidental Alt+Tab or Meta popups)
- **Compositing control** — disables blur and other compositing effects for maximum performance on Wayland
- **evdev bypass** — the toggle key works even when shortcuts are blocked, by reading the keyboard directly via evdev
- **Fullscreen auto-detection** — optional xprop-based monitor detects fullscreen windows and toggles automatically
- **Configurable shortcut** — pick any key (F1–F24) from the settings dialog
- **System tray** — background operation with desktop notifications
- **KWin Script** — window focus monitoring via native KDE scripting API

## How it works

```
              ┌──────────────────────────────────────────┐
              │              GameMode App                 │
              │                                          │
              │  ┌──────────┐    ┌───────────────────┐   │
              │  │  evdev   │    │   ShortcutManager  │   │
              │  │ Listener │───▶│  blockGlobalShort- │   │
              │  │ (F12)    │    │  cuts(true/false)  │   │
              │  └──────────┘    └───────────────────┘   │
              │       │                                    │
              │       ▼                                    │
              │  ┌──────────┐    ┌───────────────────┐   │
              │  │ KWin     │    │  KDE Manager       │   │
              │  │ Script   │    │  (config fallback) │   │
              │  └──────────┘    └───────────────────┘   │
              └──────────────────────────────────────────┘
```

When toggled **on**:
1. `blockGlobalShortcuts(true)` blocks all KDE shortcuts
2. Blur/compositing effects are suspended
3. The evdev listener keeps working because it reads `/dev/input/` directly — KDE cannot block it

When toggled **off**:
1. Shortcuts are restored
2. Compositing resumes
3. Everything returns to normal

## Installation

### Requirements

- KDE Plasma 6 (Wayland)
- Python 3.12+
- PySide6, dbus-python, PyGObject, evdev

### One-liner

```bash
git clone https://github.com/kekurttel/gamemode.git ~/gamemode
cd ~/gamemode
pip install -r requirements.txt
bash install.sh
```

Then launch `GameMode` from your application menu, or run `gamemode` from the terminal.

### Manual

```bash
# Install system dependencies (Arch Linux)
sudo pacman -S python-pyside6 python-dbus python-gobject python-evdev

# Install and run
cd ~/gamemode
bash install.sh
gamemode
```

## Usage

| Action | Method |
|--------|--------|
| Toggle on/off | Press `F12` (configurable) |
| Toggle via CLI | `gamemode --toggle` |
| Enable | `gamemode --enable` |
| Disable | `gamemode --disable` |
| Open settings | Click tray icon → Settings |
| Quit | Right-click tray → Quit |

### Changing the toggle key

Open **Settings → Kisa Yol** and press your desired key. The change takes effect immediately — both the KWin Script (for when GameMode is off) and the evdev listener (for when GameMode is on) are updated.

> **Note:** If you use a modifier combo (e.g. `Ctrl+Shift+F12`), the KWin Script handles the full combo, while evdev listens for the base key (`F12`). This ensures the toggle always works.

## CLI Commands

```bash
gamemode --toggle     # Toggle game mode
gamemode --enable     # Enable game mode
gamemode --disable    # Disable game mode
```

These can be bound to any key via KDE System Settings for a secondary toggle option.

## Structure

```
gamemode/
├── gamemode/
│   ├── main.py              # Entry point, D-Bus service
│   ├── core.py              # GameModeController (state machine)
│   ├── shortcut_manager.py  # blockGlobalShortcuts + config fallback
│   ├── kde_manager.py       # kglobalshortcutsrc backup/restore
│   ├── key_listener.py      # evdev-based key listener
│   ├── detector.py          # xprop fullscreen window detector
│   ├── settings.py          # QSettings wrapper
│   ├── logger.py            # Logging configuration
│   ├── kwin_script/         # KWin Script (window monitor + shortcut)
│   ├── ui/
│   │   ├── main_window.py   # Main application window
│   │   ├── settings_dialog.py
│   │   └── tray.py          # System tray + notifications
│   └── resources/           # Icons (SVG)
├── install.sh
├── uninstall.sh
└── requirements.txt
```

## Why not just use GameMode from Feral Interactive?

[Feral's gamemode](https://github.com/FeralInteractive/gamemode) optimizes CPU/GPU governor settings. This project optimizes your **desktop environment** — it prevents KDE from stealing focus, popping up notifications, or interrupting your game with shortcuts. They complement each other perfectly.

## License

MIT
