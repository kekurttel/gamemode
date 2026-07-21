import os
import shutil
import subprocess
import time

import dbus

from gamemode.logger import log

BACKUP_DIR = os.path.expanduser("~/.local/share/gamemode/backup")
SHORTCUTS_CONFIG = os.path.expanduser("~/.config/kglobalshortcutsrc")
KHOTKEYS_CONFIG = os.path.expanduser("~/.config/khotkeysrc")

EXCEPT_KEYS = {"gamemode-toggle"}


class KDEManager:
    def __init__(self):
        self._composition_active = True

    # ------------------------------------------------------------------ #
    #  Compositor  (Wayland-safe: compositing cannot be "suspended" on
    #  Wayland, but we disable the compositing effects that cause latency)
    # ------------------------------------------------------------------ #

    def suspend_compositing(self):
        if os.environ.get("XDG_SESSION_TYPE") == "wayland":
            log.info("Wayland – compositing cannot be suspended; disabling blur instead")
            self._set_blur(False)
            return True

        # X11 path
        try:
            self._set_effects_enabled(False)
            return True
        except Exception as e:
            log.warning("Failed to suspend compositing: %s", e)
            return False

    def resume_compositing(self):
        if os.environ.get("XDG_SESSION_TYPE") == "wayland":
            self._set_blur(True)
            return True

        try:
            self._set_effects_enabled(True)
            return True
        except Exception as e:
            log.warning("Failed to resume compositing: %s", e)
            return False

    @staticmethod
    def _set_effects_enabled(enabled):
        val = "true" if enabled else "false"
        subprocess.run(
            ["kwriteconfig5", "--file", "kwinrc", "--group", "Compositing", "--key", "Enabled", val],
            capture_output=True,
            timeout=5,
        )
        subprocess.run(
            ["kwriteconfig5", "--file", "kwinrc", "--group", "Compositing",
             "--key", "OpenGLIsUnsafe", "false" if enabled else "true"],
            capture_output=True,
            timeout=5,
        )
        bus = dbus.SessionBus()
        kwin = bus.get_object("org.kde.KWin", "/KWin")
        kwin.reconfigure(dbus_interface="org.kde.KWin")
        log.info("Compositing %s (X11)", "enabled" if enabled else "disabled")

    @staticmethod
    def _set_blur(enabled):
        val = "true" if enabled else "false"
        subprocess.run(
            ["kwriteconfig5", "--file", "kwinrc", "--group", "Plugins", "--key", "blurEnabled", val],
            capture_output=True,
            timeout=5,
        )
        bus = dbus.SessionBus()
        kwin = bus.get_object("org.kde.KWin", "/KWin")
        kwin.reconfigure(dbus_interface="org.kde.KWin")
        log.info("Blur %s (Wayland)", "enabled" if enabled else "disabled")

    # ------------------------------------------------------------------ #
    #  Shortcut backup / restore (config file approach – safety net)
    # ------------------------------------------------------------------ #

    def backup_shortcuts(self):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backed_up = []

        for cfg_path in (SHORTCUTS_CONFIG, KHOTKEYS_CONFIG):
            if not os.path.exists(cfg_path):
                continue
            basename = os.path.basename(cfg_path)
            backup_path = os.path.join(BACKUP_DIR, f"{basename}.bak.{timestamp}")
            try:
                shutil.copy2(cfg_path, backup_path)
                backed_up.append(backup_path)
                log.info("Backed up %s", cfg_path)
            except Exception as e:
                log.error("Failed to backup %s: %s", cfg_path, e)
                return False

        latest = os.path.join(BACKUP_DIR, "latest")
        try:
            if os.path.islink(latest) or os.path.exists(latest):
                os.remove(latest)
            os.symlink(timestamp, latest)
        except Exception:
            pass

        return backed_up

    def disable_shortcuts(self, except_keys=None):
        if not os.path.exists(SHORTCUTS_CONFIG):
            log.warning("kglobalshortcutsrc not found")
            return False
        try:
            with open(SHORTCUTS_CONFIG, "r", encoding="utf-8") as f:
                content = f.read()

            modified = self._disable_in_content(content, except_keys or EXCEPT_KEYS)

            with open(SHORTCUTS_CONFIG, "w", encoding="utf-8") as f:
                f.write(modified)

            log.info("Shortcuts disabled in config")
            self._reload_kglobalaccel()
            return True
        except Exception as e:
            log.error("Failed to disable shortcuts: %s", e)
            return False

    def restore_shortcuts(self):
        latest = os.path.join(BACKUP_DIR, "latest")
        if not os.path.islink(latest):
            log.warning("No backup found to restore")
            return False

        timestamp = os.readlink(latest)
        restored = False

        for cfg_path in (SHORTCUTS_CONFIG, KHOTKEYS_CONFIG):
            basename = os.path.basename(cfg_path)
            backup_path = os.path.join(BACKUP_DIR, f"{basename}.bak.{timestamp}")
            if os.path.exists(backup_path):
                try:
                    shutil.copy2(backup_path, cfg_path)
                    log.info("Restored %s", cfg_path)
                    restored = True
                except Exception as e:
                    log.error("Failed to restore %s: %s", cfg_path, e)

        if restored:
            self._reload_kglobalaccel()

        return restored

    # ------------------------------------------------------------------ #
    #  Helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _disable_in_content(content, except_keys=None):
        except_keys = except_keys or set()
        lines = content.split("\n")
        result = []
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("[") or stripped.startswith("#"):
                result.append(line)
                continue
            if "=" in stripped:
                key, _, value = stripped.partition("=")
                if key.strip() in except_keys:
                    result.append(line)
                    continue
                parts = value.split(",", 2)
                if len(parts) >= 2:
                    comment = parts[2] if len(parts) > 2 else ""
                    result.append(f"{key}=none,none,{comment}")
                    continue
            result.append(line)
        return "\n".join(result)

    @staticmethod
    def _reload_kglobalaccel():
        for cmd in (
            ["systemctl", "--user", "restart", "plasma-kglobalaccel.service"],
            ["systemctl", "--user", "restart", "plasma-kglobalaccel"],
            ["kquitapp5", "kglobalaccel5"],
        ):
            try:
                subprocess.run(cmd, capture_output=True, timeout=10)
                log.info("kglobalaccel restarted via %s", cmd[0])
                return
            except Exception:
                continue
        log.warning("Failed to restart kglobalaccel")

    @staticmethod
    def check_shortcuts_disabled():
        if not os.path.exists(SHORTCUTS_CONFIG):
            return False
        try:
            with open(SHORTCUTS_CONFIG, "r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if "=" not in stripped or stripped.startswith(("[", "#")):
                        continue
                    parts = stripped.split("=", 1)
                    if len(parts) < 2:
                        continue
                    fields = parts[1].split(",", 2)
                    if len(fields) >= 2:
                        if fields[1].strip() not in ("none", ""):
                            return False
            return True
        except Exception:
            return False
