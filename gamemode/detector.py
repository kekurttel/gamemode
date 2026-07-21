import re
import subprocess

from PySide6.QtCore import QObject, QTimer, Signal


class WindowDetector(QObject):
    fullscreen_detected = Signal()
    fullscreen_closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check)
        self._active = False
        self._required_count = 10  # ~5 s at 500 ms
        self._count = 0

    def start(self, interval_ms=500):
        self._timer.start(interval_ms)

    def stop(self):
        self._timer.stop()

    @property
    def required_count(self):
        return self._required_count

    @required_count.setter
    def required_count(self, seconds):
        self._required_count = max(1, seconds * 2)

    def _check(self):
        try:
            fullscreen = self._has_fullscreen_window()
        except Exception:
            return

        if fullscreen and not self._active:
            self._count += 1
            if self._count >= self._required_count:
                self._active = True
                self._count = 0
                self.fullscreen_detected.emit()
        elif not fullscreen and self._active:
            self._count += 1
            if self._count >= 3:  # ~1.5 s debounce for closing
                self._active = False
                self._count = 0
                self.fullscreen_closed.emit()
        else:
            self._count = 0

    @staticmethod
    def _has_fullscreen_window():
        result = subprocess.run(
            ["xprop", "-root", "_NET_CLIENT_LIST"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode != 0:
            return False

        wids = re.findall(r"0x[0-9a-fA-F]+", result.stdout)
        for wid in wids:
            try:
                r = subprocess.run(
                    ["xprop", "-id", wid, "_NET_WM_STATE"],
                    capture_output=True,
                    text=True,
                    timeout=1,
                )
                if "_NET_WM_STATE_FULLSCREEN" in r.stdout:
                    return True
            except Exception:
                continue
        return False
