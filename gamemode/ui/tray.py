import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap, QColor, QPainter, QBrush
from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication


class TrayManager:
    def __init__(self, controller, main_window, settings=None, parent=None):
        self._controller = controller
        self._main_window = main_window
        self._settings = settings

        self._tray = QSystemTrayIcon(parent)
        self._menu = QMenu()

        # Build menu
        self._toggle_action = self._menu.addAction("GameMode'i Ac")
        self._toggle_action.triggered.connect(self._on_toggle)

        self._menu.addSeparator()

        show_action = self._menu.addAction("Pencereyi Goster")
        show_action.triggered.connect(self._show_window)

        settings_action = self._menu.addAction("Ayarlar")
        settings_action.triggered.connect(self._show_settings)

        self._menu.addSeparator()

        quit_action = self._menu.addAction("Cikis")
        quit_action.triggered.connect(self._quit)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)

        self._tray.show()

        # Initial icon
        self.update_state(False)

    def _on_toggle(self):
        self._controller.toggle()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()

    def _show_window(self):
        self._main_window.show()
        self._main_window.raise_()
        self._main_window.activateWindow()

    def _show_settings(self):
        from gamemode.ui.settings_dialog import SettingsDialog

        dlg = SettingsDialog(self._main_window, self._settings)
        dlg.shortcut_changed.connect(self._main_window._on_shortcut_changed)
        dlg.exec()

    @staticmethod
    def _quit():
        QApplication.instance().quit()

    # ------------------------------------------------------------------ #
    #  State
    # ------------------------------------------------------------------ #

    def update_state(self, active):
        ico = self._make_icon(active)
        self._tray.setIcon(ico)
        self._tray.setToolTip("GameMode: " + ("Aktif" if active else "Pasif"))
        self._toggle_action.setText(
            "GameMode'i Kapat" if active else "GameMode'i Ac"
        )

    @staticmethod
    def _make_icon(active):
        color = QColor(0, 200, 83) if active else QColor(255, 68, 68)
        pm = QPixmap(64, 64)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(6, 6, 52, 52)
        glow = QColor(color)
        glow.setAlpha(40)
        p.setBrush(QBrush(glow))
        p.drawEllipse(0, 0, 64, 64)
        p.end()
        return QIcon(pm)

    # ------------------------------------------------------------------ #
    #  Notifications
    # ------------------------------------------------------------------ #

    def show_notification(self, title, message):
        try:
            import dbus
            bus = dbus.SessionBus()
            notify = bus.get_object(
                "org.freedesktop.Notifications",
                "/org/freedesktop/Notifications",
            )
            iface = dbus.Interface(notify, "org.freedesktop.Notifications")
            iface.Notify(
                "GameMode", 0, "", title, message, [],
                {"urgency": 1}, 5000,
            )
        except Exception:
            try:
                self._tray.showMessage(title, message, QSystemTrayIcon.Information, 3000)
            except Exception:
                pass
