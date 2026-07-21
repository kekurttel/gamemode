#!/usr/bin/env python3
import sys
import os
import signal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.realpath(__file__))))


import dbus
import dbus.service
import dbus.mainloop.glib

from PySide6.QtCore import QSharedMemory, QTimer
from PySide6.QtWidgets import QApplication

from gi.repository import GLib

from gamemode.logger import log
from gamemode.settings import Settings
from gamemode.core import GameModeController
from gamemode.detector import WindowDetector
from gamemode.ui.main_window import MainWindow
from gamemode.ui.tray import TrayManager
from gamemode.key_listener import KeyListener


class DetectorService(dbus.service.Object):
    """D-Bus service that the KWin Script calls when a fullscreen window
    appears / disappears."""

    def __init__(self, controller, detector):
        self._controller = controller
        self._detector = detector
        bus_name = dbus.service.BusName(
            "org.kde.gamemode.Detector", bus=dbus.SessionBus()
        )
        dbus.service.Object.__init__(self, bus_name, "/Detector")

    @dbus.service.method("org.kde.gamemode.Detector", in_signature="", out_signature="")
    def onGameStarted(self):
        log.info("KWin Script: fullscreen window detected")
        self._controller.enable()

    @dbus.service.method("org.kde.gamemode.Detector", in_signature="", out_signature="")
    def onGameEnded(self):
        log.info("KWin Script: fullscreen window closed")
        self._controller.disable()

    @dbus.service.method("org.kde.gamemode.Detector", in_signature="", out_signature="b")
    def onToggle(self):
        self._controller.toggle()
        active = self._controller.is_active
        log.info("F12 toggle — active=%s", active)
        return active


class GameModeApp:
    def __init__(self):
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)

        self._app = QApplication(sys.argv)
        self._app.setApplicationName("gamemode")
        self._app.setOrganizationName("gamemode")
        self._app.setQuitOnLastWindowClosed(False)
        self._app.aboutToQuit.connect(self._on_quit)

        self._settings = Settings()
        self._controller = GameModeController()
        self._detector = WindowDetector()

        self._window = MainWindow(self._controller, self._settings)
        self._tray = TrayManager(self._controller, self._window, self._settings)
        shortcut = self._settings.toggle_shortcut
        self._key_listener = KeyListener(self._on_key_toggle, "KEY_" + shortcut.split("+")[-1])

        self._connect()
        self._register_dbus_service()
        self._load_kwin_script()
        self._setup_detector()

        self._key_listener.start()
        self._window.show()

        log.info("GameMode application started")

    def _connect(self):
        self._controller.state_changed.connect(self._on_state_changed)
        self._window.shortcut_changed.connect(self._on_shortcut_changed)

    def _on_state_changed(self, active):
        self._window.update_state(active)
        self._tray.update_state(active)
        self._notify(active)

    def _notify(self, active):
        if active:
            self._tray.show_notification(
                "GameMode Aktif",
                "Kisayollar devre disi birakildi, efektler durduruldu",
            )
        else:
            self._tray.show_notification(
                "GameMode Pasif",
                "Kisayollar ve efektler geri yuklendi",
            )

    def _load_kwin_script(self):
        import subprocess
        try:
            bus = dbus.SessionBus()
            kwin = bus.get_object("org.kde.KWin", "/Scripting")
            for iface in ("org.kde.kwin.Scripting", "org.kde.KWin.Scripting"):
                try:
                    kwin.loadScript("gamemode-window-monitor", dbus_interface=iface)
                    kwin.start(dbus_interface=iface)
                    log.info("KWin Script loaded via %s", iface)
                    return
                except Exception:
                    continue
        except Exception:
            pass
        log.warning("KWin D-Bus loading failed — trying kwinrc enable")
        subprocess.run(
            ["kwriteconfig5", "--file", "kwinrc", "--group", "Plugins",
             "--key", "gamemode-window-monitorEnabled", "true"],
            capture_output=True, timeout=5,
        )
        subprocess.run(
            ["dbus-send", "--session", "--dest=org.kde.KWin", "--type=method_call",
             "--print-reply", "/KWin", "org.kde.KWin.reconfigure"],
            capture_output=True, timeout=5,
        )
        log.info("KWin script enabled in kwinrc — may need logout/login to activate")

    def _register_dbus_service(self):
        try:
            self._dbus_service = DetectorService(self._controller, self._detector)
            log.info("D-Bus service org.kde.gamemode.Detector registered")
        except Exception as e:
            log.warning("Could not register D-Bus service: %s", e)

    def _setup_detector(self):
        if self._settings.auto_detect:
            self._detector.required_count = self._settings.auto_detect_delay
            self._detector.fullscreen_detected.connect(self._on_game_start)
            self._detector.fullscreen_closed.connect(self._on_game_end)
            self._detector.start()
            log.info(
                "xprop auto-detection started (interval=%ds)",
                self._settings.auto_detect_delay,
            )

    def _on_shortcut_changed(self, shortcut):
        self._key_listener.update_key(shortcut)

    def _on_key_toggle(self):
        log.info("Toggle key pressed")
        self._controller.toggle()

    def _on_game_start(self):
        log.info("xprop: fullscreen window detected — enabling GameMode")
        self._controller.enable()

    def _on_game_end(self):
        log.info("xprop: fullscreen window closed — disabling GameMode")
        self._controller.disable()

    def _on_quit(self):
        self._key_listener.stop()
        if self._controller.is_active:
            log.info("Shutting down — disabling GameMode")
            self._controller.disable()

    def run(self):
        return self._app.exec()


def main():
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        try:
            import dbus
            bus = dbus.SessionBus()
            obj = bus.get_object("org.kde.gamemode.Detector", "/Detector")
            iface = dbus.Interface(obj, "org.kde.gamemode.Detector")
            if cmd in ("--toggle", "-t"):
                r = iface.onToggle(dbus_interface="org.kde.gamemode.Detector")
                print(f"GameMode {'Aktif' if r else 'Pasif'}")
            elif cmd in ("--stop", "-s", "--disable", "-d"):
                iface.onGameEnded()
                print("GameMode durduruldu")
            elif cmd in ("--start", "--enable", "-e"):
                iface.onGameStarted()
                print("GameMode baslatildi")
            else:
                print(f"Bilinmeyen: {cmd}")
                print("Kullanim: gamemode [--toggle|--stop|--start]")
                sys.exit(1)
        except Exception:
            print("GameMode servisi calismiyor")
            sys.exit(1)
        return

    shm = QSharedMemory("gamemode-application")
    if shm.attach():
        shm.detach()
    if not shm.create(1):
        log.warning("Another instance is already running")
        sys.exit(1)

    signal.signal(signal.SIGTERM, lambda *_: QApplication.instance().quit())
    signal.signal(signal.SIGINT, lambda *_: QApplication.instance().quit())

    app = GameModeApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
