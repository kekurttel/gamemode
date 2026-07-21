import os

from PySide6.QtCore import QSettings, QByteArray

SETTINGS_FILE = os.path.expanduser("~/.config/gamemode/settings.conf")


class Settings:
    def __init__(self):
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        self._s = QSettings(SETTINGS_FILE, QSettings.IniFormat)

    @property
    def auto_detect(self):
        return self._s.value("general/auto_detect", True, type=bool)

    @auto_detect.setter
    def auto_detect(self, value):
        self._s.setValue("general/auto_detect", value)

    @property
    def auto_detect_delay(self):
        return self._s.value("general/auto_detect_delay", 5, type=int)

    @auto_detect_delay.setter
    def auto_detect_delay(self, value):
        self._s.setValue("general/auto_detect_delay", max(1, min(value, 60)))

    @property
    def start_on_boot(self):
        return self._s.value("general/start_on_boot", False, type=bool)

    @start_on_boot.setter
    def start_on_boot(self, value):
        self._s.setValue("general/start_on_boot", value)

    @property
    def close_to_tray(self):
        return self._s.value("general/close_to_tray", True, type=bool)

    @close_to_tray.setter
    def close_to_tray(self, value):
        self._s.setValue("general/close_to_tray", value)

    @property
    def disable_all_categories(self):
        return self._s.value("shortcuts/all_categories", True, type=bool)

    @disable_all_categories.setter
    def disable_all_categories(self, value):
        self._s.setValue("shortcuts/all_categories", value)

    @property
    def custom_categories(self):
        return self._s.value("shortcuts/custom_categories", [], type=list)

    @custom_categories.setter
    def custom_categories(self, value):
        self._s.setValue("shortcuts/custom_categories", [v for v in value])

    @property
    def toggle_shortcut(self):
        return self._s.value("general/toggle_shortcut", "F12", type=str)

    @toggle_shortcut.setter
    def toggle_shortcut(self, value):
        self._s.setValue("general/toggle_shortcut", value)

    @property
    def window_geometry(self):
        return self._s.value("window/geometry", QByteArray(), type=QByteArray)

    @window_geometry.setter
    def window_geometry(self, value):
        self._s.setValue("window/geometry", value)

    def sync(self):
        self._s.sync()
