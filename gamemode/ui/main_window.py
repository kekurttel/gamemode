from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPixmap, QColor, QBrush
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
)

from gamemode.logger import log


class MainWindow(QWidget):
    shortcut_changed = Signal(str)

    def __init__(self, controller, settings, parent=None):
        super().__init__(parent)
        self._controller = controller
        self._settings = settings

        self.setWindowTitle("GameMode")
        self.setFixedSize(380, 320)
        self._setup_ui()
        self._apply_theme()

        active = self._controller.is_active
        self._update_ui(active)

    # ------------------------------------------------------------------ #
    #  UI construction
    # ------------------------------------------------------------------ #

    def _setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(40, 24, 40, 24)

        # Title
        title = QLabel("GameMode")
        title.setAlignment(Qt.AlignCenter)
        f = QFont()
        f.setPointSize(22)
        f.setBold(True)
        title.setFont(f)
        layout.addWidget(title)

        # Subtitle
        sub = QLabel("Oyun Modu Kontrol Paneli")
        sub.setAlignment(Qt.AlignCenter)
        sf = QFont()
        sf.setPointSize(10)
        sub.setFont(sf)
        layout.addWidget(sub)

        layout.addStretch(1)

        # LED indicator
        led_row = QHBoxLayout()
        led_row.addStretch()
        self._led = QLabel()
        self._led.setFixedSize(48, 48)
        self._led.setAlignment(Qt.AlignCenter)
        led_row.addWidget(self._led)
        led_row.addStretch()
        layout.addLayout(led_row)

        # Status text
        self._status = QLabel("Pasif")
        self._status.setAlignment(Qt.AlignCenter)
        sf2 = QFont()
        sf2.setPointSize(13)
        self._status.setFont(sf2)
        layout.addWidget(self._status)

        layout.addStretch(1)

        # Toggle button
        self._btn = QPushButton("GAMEMODE'I AC")
        self._btn.setFixedHeight(56)
        self._btn.setCursor(Qt.PointingHandCursor)
        self._btn.clicked.connect(self._on_toggle)
        layout.addWidget(self._btn)

        # Settings
        self._settings_btn = QPushButton("Ayarlar")
        self._settings_btn.setFixedHeight(38)
        self._settings_btn.setCursor(Qt.PointingHandCursor)
        self._settings_btn.clicked.connect(self._show_settings)
        layout.addWidget(self._settings_btn)

        self.setLayout(layout)

    def _apply_theme(self):
        self.setStyleSheet(
            """
        QWidget {
            background-color: #1a1a2e;
            color: #e0e0e0;
        }
        QPushButton {
            background-color: #16213e;
            border: 2px solid #0f3460;
            border-radius: 10px;
            color: #e0e0e0;
            font-size: 14px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #1a3a6a;
            border-color: #e94560;
        }
        QPushButton:pressed {
            background-color: #0f2860;
        }
        QLabel {
            color: #e0e0e0;
        }
        """
        )

    # ------------------------------------------------------------------ #
    #  State updates
    # ------------------------------------------------------------------ #

    def _on_toggle(self):
        self._controller.toggle()

    def update_state(self, active):
        self._update_ui(active)

    def _update_ui(self, active):
        if active:
            self._status.setText("Aktif")
            self._btn.setText("GAMEMODE'I KAPAT")
            self._btn.setStyleSheet(
                """
            QPushButton {
                background-color: #1b4332;
                border: 2px solid #2d6a4f;
                border-radius: 10px;
                color: #95d5b2;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2d6a4f;
                border-color: #40916c;
            }
            """
            )
            self._led.setPixmap(self._make_led(QColor(0, 200, 83)))
        else:
            self._status.setText("Pasif")
            self._btn.setText("GAMEMODE'I AC")
            self._btn.setStyleSheet(
                """
            QPushButton {
                background-color: #16213e;
                border: 2px solid #0f3460;
                border-radius: 10px;
                color: #e0e0e0;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1a3a6a;
                border-color: #e94560;
            }
            """
            )
            self._led.setPixmap(self._make_led(QColor(255, 68, 68)))

    @staticmethod
    def _make_led(color):
        pm = QPixmap(48, 48)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(4, 4, 40, 40)
        glow = QColor(color)
        glow.setAlpha(50)
        p.setBrush(QBrush(glow))
        p.drawEllipse(0, 0, 48, 48)
        p.end()
        return pm

    # ------------------------------------------------------------------ #
    #  Settings
    # ------------------------------------------------------------------ #

    def _show_settings(self):
        from gamemode.ui.settings_dialog import SettingsDialog

        dlg = SettingsDialog(self, self._settings)
        dlg.shortcut_changed.connect(self._on_shortcut_changed)
        dlg.shortcut_changed.connect(self.shortcut_changed.emit)
        dlg.exec()

    def _on_shortcut_changed(self, shortcut):
        import subprocess
        subprocess.run(
            ["kwriteconfig5", "--file", "kglobalshortcutsrc",
             "--group", "kwin", "--key", "gamemode-toggle",
             f"F12,{shortcut},GameMode Ac/Kapat"],
            stderr=subprocess.DEVNULL,
        )
        import dbus
        try:
            bus = dbus.SessionBus()
            kwin = bus.get_object("org.kde.KWin", "/Scripting")
            kwin.unloadScript("gamemode-window-monitor",
                              dbus_interface="org.kde.kwin.Scripting")
            kwin.loadScript("gamemode-window-monitor",
                            dbus_interface="org.kde.kwin.Scripting")
            kwin.start(dbus_interface="org.kde.kwin.Scripting")
            log.info("KWin script reloaded with shortcut: %s", shortcut)
        except Exception as e:
            log.warning("Could not reload KWin script: %s", e)

    # ------------------------------------------------------------------ #
    #  Window behaviour
    # ------------------------------------------------------------------ #

    def closeEvent(self, event):
        if self._settings.close_to_tray:
            event.ignore()
            self.hide()
        else:
            self._controller.disable()
            event.accept()
