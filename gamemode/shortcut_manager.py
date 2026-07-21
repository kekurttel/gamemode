import dbus

from gamemode.logger import log

DBUS_SERVICE = "org.kde.kglobalaccel"
DBUS_PATH = "/kglobalaccel"
DBUS_IFACE = "org.kde.KGlobalAccel"


class ShortcutManager:
    def __init__(self, kde_manager=None):
        self._kde = kde_manager

    def _call_kglobalaccel(self, block):
        bus = dbus.SessionBus()
        obj = bus.get_object(DBUS_SERVICE, DBUS_PATH)
        iface = dbus.Interface(obj, DBUS_IFACE)
        iface.blockGlobalShortcuts(block)

    def suspend(self):
        try:
            if self._kde:
                self._kde.backup_shortcuts()
            self._call_kglobalaccel(True)
            log.info("Shortcuts blocked via kglobalaccel.blockGlobalShortcuts")
            return True
        except Exception as e:
            log.warning("blockGlobalShortcuts failed: %s", e)
            if self._kde:
                log.info("Falling back to config-based disable")
                return self._kde.disable_shortcuts()
            return False

    def resume(self):
        try:
            self._call_kglobalaccel(False)
            log.info("Shortcuts unblocked via kglobalaccel.blockGlobalShortcuts")
            return True
        except Exception as e:
            log.warning("blockGlobalShortcuts(false) failed: %s", e)
            if self._kde:
                log.info("Falling back to config-based restore")
                return self._kde.restore_shortcuts()
            return False