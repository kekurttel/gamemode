import select
import threading

from gamemode.logger import log

try:
    import evdev
    HAS_EVDEV = True
except ImportError:
    HAS_EVDEV = False


class KeyListener:
    def __init__(self, callback, key="KEY_F12"):
        self._callback = callback
        self._target_code = 0
        if HAS_EVDEV:
            self._target_code = evdev.ecodes.ecodes.get(key, 0)
        self._thread = None
        self._running = False

    def start(self):
        if not HAS_EVDEV or not self._target_code:
            log.info("evdev unavailable — key listener disabled")
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        log.info("Key listener started (code=%d)", self._target_code)

    def update_key(self, shortcut):
        if not HAS_EVDEV:
            return
        key = shortcut.split("+")[-1]
        code = evdev.ecodes.ecodes.get("KEY_" + key, 0)
        if code:
            self._target_code = code
            log.info("Key listener updated to %s (code=%d)", key, code)
        else:
            log.warning("Unknown key: %s", key)

    def stop(self):
        self._running = False

    def _run(self):
        try:
            devices = []
            for path in evdev.list_devices():
                try:
                    d = evdev.InputDevice(path)
                    name = d.name.lower()
                    if "keyboard" in name or "kbd" in name:
                        devices.append(d)
                    else:
                        d.close()
                except Exception:
                    pass
            if not devices:
                log.warning("No keyboard evdev devices found")
                return
            while self._running:
                fds = [d.fd for d in devices]
                r, _, _ = select.select(fds, [], [], 0.5)
                for d in devices:
                    if d.fd in r:
                        for event in d.read():
                            if event.type == evdev.ecodes.EV_KEY and event.code == self._target_code and event.value == 1:
                                self._callback()
            for d in devices:
                try:
                    d.close()
                except Exception:
                    pass
        except Exception as e:
            log.warning("Key listener error: %s", e)
