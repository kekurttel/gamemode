#!/usr/bin/env bash
# GameMode — KDE Plasma Game Mode uninstaller
set -euo pipefail

APP_DIR="${HOME}/.local/share/gamemode"
BIN_DIR="${HOME}/.local/bin"
DESKTOP_DIR="${HOME}/.local/share/applications"
AUTOSTART_DIR="${HOME}/.config/autostart"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

info "Removing GameMode …"

rm -f "${BIN_DIR}/gamemode"
rm -f "${DESKTOP_DIR}/gamemode.desktop"
rm -f "${AUTOSTART_DIR}/gamemode.desktop"

# Remove KWin Script
kpackagetool5 --type KWin/Script --remove gamemode-window-monitor 2>/dev/null || true
kpackagetool5 --type KWin/Script --remove gamemode-shortcuts 2>/dev/null || true
rm -rf "${HOME}/.local/share/gamemode-window-monitor" 2>/dev/null || true

# Restore shortcuts if they were left disabled
if [ -f "${APP_DIR}/gamemode/state" ]; then
    warn "Previous session left shortcuts disabled — restoring from backup …"
    python3 -c "
import sys
sys.path.insert(0, '${APP_DIR}')
from gamemode.kde_manager import KDEManager
KDEManager().restore_shortcuts()
KDEManager().resume_compositing()
" 2>/dev/null || true
fi

if [ -d "$APP_DIR" ]; then
    rm -rf "$APP_DIR"
fi

info "GameMode removed. Shortcuts should be restored."
