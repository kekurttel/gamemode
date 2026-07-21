import os
import time

from PySide6.QtCore import QObject, Signal

from gamemode.logger import log
from gamemode.kde_manager import KDEManager
from gamemode.shortcut_manager import ShortcutManager

STATE_FILE = os.path.expanduser("~/.local/share/gamemode/state")


class GameModeController(QObject):
    state_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._kde = KDEManager()
        self._shortcuts = ShortcutManager(self._kde)
        self._active = False
        self._recover_if_needed()

    # ------------------------------------------------------------------ #
    #  Crash recovery
    # ------------------------------------------------------------------ #

    def _recover_if_needed(self):
        if os.path.exists(STATE_FILE):
            log.warning("Crash recovery: previous session left shortcuts disabled")
            try:
                os.remove(STATE_FILE)
                self._kde.restore_shortcuts()
                self._kde.resume_compositing()
                log.info("Recovery complete – shortcuts restored")
            except Exception as e:
                log.error("Recovery failed: %s", e)
        elif self._kde.check_shortcuts_disabled():
            log.warning("Shortcuts appear disabled but no state file — restoring")
            try:
                self._kde.restore_shortcuts()
                self._kde.resume_compositing()
            except Exception as e:
                log.error("Recovery failed: %s", e)

    # ------------------------------------------------------------------ #
    #  Public API
    # ------------------------------------------------------------------ #

    @property
    def is_active(self):
        return self._active

    def enable(self):
        if self._active:
            log.info("Already active — ignoring")
            return False

        log.info("Enabling GameMode ...")

        try:
            if not self._kde.backup_shortcuts():
                log.warning("Shortcut backup may be incomplete")

            if not self._shortcuts.suspend():
                log.error("Failed to disable shortcuts")
                self._kde.resume_compositing()
                return False

            self._kde.suspend_compositing()

            self._active = True
            self._write_state()
            log.info("GameMode enabled")
            self.state_changed.emit(True)
            return True
        except Exception as e:
            log.error("Failed to enable GameMode: %s", e)
            self._rollback()
            return False

    def disable(self):
        if not self._active:
            log.info("Already inactive — ignoring")
            return False

        log.info("Disabling GameMode ...")

        try:
            self._kde.resume_compositing()

            if not self._shortcuts.resume():
                log.error("Failed to restore shortcuts")

            self._active = False
            self._clear_state()
            log.info("GameMode disabled")
            self.state_changed.emit(False)
            return True
        except Exception as e:
            log.error("Failed to disable GameMode: %s", e)
            return False

    def toggle(self):
        return self.disable() if self._active else self.enable()

    # ------------------------------------------------------------------ #
    #  State file (for crash detection)
    # ------------------------------------------------------------------ #

    def _write_state(self):
        try:
            os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
            with open(STATE_FILE, "w") as f:
                f.write(str(time.time()))
        except Exception:
            pass

    def _clear_state(self):
        try:
            if os.path.exists(STATE_FILE):
                os.remove(STATE_FILE)
        except Exception:
            pass

    def _rollback(self):
        log.info("Rolling back ...")
        self._kde.resume_compositing()
        self._shortcuts.resume()
        self._active = False
        self._clear_state()
