#!/usr/bin/env bash
# GameMode — KDE Plasma Game Mode installer
set -euo pipefail

APP_DIR="${HOME}/.local/share/gamemode"
BIN_DIR="${HOME}/.local/bin"
DESKTOP_DIR="${HOME}/.local/share/applications"
AUTOSTART_DIR="${HOME}/.config/autostart"
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

# ------------------------------------------------------------------
#  Dependency checks
# ------------------------------------------------------------------
check_deps() {
    local missing=0
    for cmd in python3 kwriteconfig5 kpackagetool5 xprop dbus-send; do
        if ! command -v "$cmd" &>/dev/null; then
            warn "Missing dependency: $cmd"
            missing=1
        fi
    done

    # PySide6
    if ! python3 -c "import PySide6" 2>/dev/null; then
        warn "PySide6 is not installed (pip install PySide6)"
        missing=1
    fi

    # dbus-python
    if ! python3 -c "import dbus" 2>/dev/null; then
        warn "dbus-python is not installed (pip install dbus-python)"
        missing=1
    fi

    if [ "$missing" -ne 0 ]; then
        error "Please install the missing dependencies and re-run install.sh"
        exit 1
    fi
}

# ------------------------------------------------------------------
#  Install
# ------------------------------------------------------------------
install() {
    info "Installing GameMode to ${APP_DIR} …"

    mkdir -p "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR"

    # Copy the gamemode package (preserve structure)
    cp -r "$PROJECT_DIR/gamemode" "$APP_DIR/"
    chmod +x "$APP_DIR/gamemode/main.py"

    # Symlink launcher
    ln -sf "$APP_DIR/gamemode/main.py" "$BIN_DIR/gamemode"

    # .desktop file
    cat > "${DESKTOP_DIR}/gamemode.desktop" <<-EOF
	[Desktop Entry]
	Name=GameMode
	Comment=KDE Game Mode — oyun sirasinda kisayollari ve efektleri devre disi birakir
	Exec=QT_QPA_PLATFORM=wayland python3 ${APP_DIR}/gamemode/main.py
	Icon=${APP_DIR}/gamemode/resources/icon.svg
	Terminal=false
	Type=Application
	Categories=Game;Utility;
	StartupNotify=false
	X-KDE-StartupNotify=false
	EOF

    # Install KWin Script (remove old package name first if present)
    info "Installing KWin Script …"
    kpackagetool5 --type KWin/Script --remove gamemode-shortcuts 2>/dev/null || true
    kpackagetool5 --type KWin/Script --remove gamemode-window-monitor 2>/dev/null || true
    rm -rf "${HOME}/.local/share/gamemode-window-monitor" 2>/dev/null || true
    if [ -f "${APP_DIR}/gamemode/kwin_script/contents/code/main.js" ]; then
        kpackagetool5 --type KWin/Script --install "${APP_DIR}/gamemode/kwin_script" 2>/dev/null \
            || kpackagetool5 --type KWin/Script --upgrade "${APP_DIR}/gamemode/kwin_script" 2>/dev/null \
            || warn "KWin Script could not be installed (non-fatal)"
    fi

    # Enable the script in kwinrc so KWin loads it automatically
    kwriteconfig5 --file kwinrc --group Plugins --key gamemode-window-monitorEnabled true

    # Autostart (optional)
    echo ""
    read -r -p "GameMode otomatik baslasin mi? [y/N] " yn
    if [[ "$yn" =~ ^[yY] ]]; then
        mkdir -p "$AUTOSTART_DIR"
        cp "${DESKTOP_DIR}/gamemode.desktop" "${AUTOSTART_DIR}/gamemode.desktop"
        info "Autostart enabled"
    fi

    info "Installation complete!"
    echo ""
    echo "  Uygulamayi baslatmak icin:  gamemode"
    echo "  veya uygulama menusunden:   GameMode"
    echo ""
    echo "  Log dosyasi:                ${HOME}/.local/share/gamemode/gamemode.log"
    echo "  Ayarlar:                    ${HOME}/.config/gamemode/settings.conf"
    echo "  Yedekler:                   ${HOME}/.local/share/gamemode/backup/"
    echo ""
}

# ------------------------------------------------------------------
#  Uninstall
# ------------------------------------------------------------------
uninstall() {
    info "Removing GameMode …"

    rm -f "${BIN_DIR}/gamemode"
    rm -f "${DESKTOP_DIR}/gamemode.desktop"
    rm -f "${AUTOSTART_DIR}/gamemode.desktop"

    # Remove KWin Script
    kpackagetool5 --type KWin/Script --remove gamemode-window-monitor 2>/dev/null || true
    kpackagetool5 --type KWin/Script --remove gamemode-shortcuts 2>/dev/null || true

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
}

# ------------------------------------------------------------------
#  Main
# ------------------------------------------------------------------
case "${1:-install}" in
    install)
        check_deps
        install
        ;;
    uninstall)
        uninstall
        ;;
    *)
        echo "Usage: $0 [install|uninstall]"
        exit 1
        ;;
esac
