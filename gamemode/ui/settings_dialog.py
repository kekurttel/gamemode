import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QCheckBox,
    QSpinBox,
    QLabel,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QKeySequenceEdit,
    QDialogButtonBox,
)

SHORTCUT_CATEGORIES = [
    ("kwin", "KWin Pencere Yoneticisi"),
    ("plasmashell", "Plasma Masaustu"),
    ("krunner", "Uygulama Baslatici"),
    ("khotkeys", "Ozel Kisa Yollar"),
    ("systemsettings", "Sistem Ayarlari"),
    ("other", "Diger Uygulamalar"),
]


from PySide6.QtCore import Signal

class SettingsDialog(QDialog):
    shortcut_changed = Signal(str)

    def __init__(self, parent, settings=None):
        super().__init__(parent)
        self._settings = settings

        self.setWindowTitle("GameMode Ayarlar")
        self.setFixedSize(460, 420)
        self._setup_ui()
        self._load()
        self._apply_theme()

    # ------------------------------------------------------------------ #
    #  UI
    # ------------------------------------------------------------------ #

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ---- Auto-detect ----
        g1 = QGroupBox("Otomatik Algilama")
        g1l = QVBoxLayout()

        self._auto_cb = QCheckBox("Tam ekran uygulamalari otomatik algila")
        g1l.addWidget(self._auto_cb)

        dl = QHBoxLayout()
        dl.addWidget(QLabel("Algilama suresi (saniye):"))
        self._delay_spin = QSpinBox()
        self._delay_spin.setRange(1, 60)
        self._delay_spin.setSuffix(" sn")
        dl.addWidget(self._delay_spin)
        dl.addStretch()
        g1l.addLayout(dl)

        g1.setLayout(g1l)
        layout.addWidget(g1)

        # ---- Behaviour ----
        g2 = QGroupBox("Davranis")
        g2l = QVBoxLayout()

        self._boot_cb = QCheckBox("Sistem baslangicinda baslat")
        g2l.addWidget(self._boot_cb)

        self._tray_cb = QCheckBox("Pencere kapatilinca tepsiye kucult")
        g2l.addWidget(self._tray_cb)

        g2.setLayout(g2l)
        layout.addWidget(g2)

        # ---- Toggle Shortcut ----
        gs = QGroupBox("Kisa Yol")
        gsl = QVBoxLayout()
        gsl.addWidget(QLabel("GameMode ac/kapat tuşu:"))
        self._shortcut_edit = QKeySequenceEdit()
        self._shortcut_edit.setKeySequence(QKeySequence("F12"))
        gsl.addWidget(self._shortcut_edit)
        gs.setLayout(gsl)
        layout.addWidget(gs)

        # ---- Shortcut categories ----
        g3 = QGroupBox("Kisayol Kategorileri")
        g3l = QVBoxLayout()

        self._all_cb = QCheckBox("Tum kisayollari devre disi birak")
        g3l.addWidget(self._all_cb)

        self._cat_list = QListWidget()
        for cid, cname in SHORTCUT_CATEGORIES:
            item = QListWidgetItem(cname)
            item.setData(Qt.UserRole, cid)
            item.setCheckState(Qt.Checked)
            self._cat_list.addItem(item)
        self._cat_list.setEnabled(False)
        g3l.addWidget(self._cat_list)

        self._all_cb.toggled.connect(self._cat_list.setEnabled)

        g3.setLayout(g3l)
        layout.addWidget(g3)

        # ---- Buttons ----
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self._save)
        bb.rejected.connect(self.reject)
        layout.addWidget(bb)

    def _apply_theme(self):
        self.setStyleSheet(
            """
        QDialog {
            background-color: #1a1a2e;
            color: #e0e0e0;
        }
        QGroupBox {
            border: 2px solid #0f3460;
            border-radius: 8px;
            margin-top: 10px;
            font-weight: bold;
            color: #e94560;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QCheckBox {
            color: #e0e0e0;
            spacing: 8px;
        }
        QCheckBox::indicator {
            width: 18px;
            height: 18px;
        }
        QSpinBox {
            background-color: #16213e;
            color: #e0e0e0;
            border: 1px solid #0f3460;
            border-radius: 4px;
            padding: 4px;
        }
        QListWidget {
            background-color: #16213e;
            color: #e0e0e0;
            border: 1px solid #0f3460;
            border-radius: 4px;
        }
        QPushButton {
            background-color: #16213e;
            border: 2px solid #0f3460;
            border-radius: 6px;
            color: #e0e0e0;
            padding: 8px 16px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #1a3a6a;
            border-color: #e94560;
        }
        """
        )

    # ------------------------------------------------------------------ #
    #  Load / Save
    # ------------------------------------------------------------------ #

    def _load(self):
        s = self._settings
        self._auto_cb.setChecked(s.auto_detect)
        self._delay_spin.setValue(s.auto_detect_delay)
        self._boot_cb.setChecked(s.start_on_boot)
        self._tray_cb.setChecked(s.close_to_tray)
        self._all_cb.setChecked(s.disable_all_categories)
        self._shortcut_edit.setKeySequence(QKeySequence(s.toggle_shortcut))

        custom = s.custom_categories
        for i in range(self._cat_list.count()):
            item = self._cat_list.item(i)
            item.setCheckState(
                Qt.Checked if item.data(Qt.UserRole) in custom else Qt.Unchecked
            )

    def _save(self):
        s = self._settings
        s.auto_detect = self._auto_cb.isChecked()
        s.auto_detect_delay = self._delay_spin.value()
        s.start_on_boot = self._boot_cb.isChecked()
        s.close_to_tray = self._tray_cb.isChecked()
        s.disable_all_categories = self._all_cb.isChecked()
        s.toggle_shortcut = self._shortcut_edit.keySequence().toString()

        cats = []
        for i in range(self._cat_list.count()):
            item = self._cat_list.item(i)
            if item.checkState() == Qt.Checked:
                cats.append(item.data(Qt.UserRole))
        s.custom_categories = cats

        s.sync()
        self._update_autostart()
        self.shortcut_changed.emit(s.toggle_shortcut)
        self.accept()

    # ------------------------------------------------------------------ #
    #  Autostart
    # ------------------------------------------------------------------ #

    def _update_autostart(self):
        dst = os.path.expanduser("~/.config/autostart/gamemode.desktop")
        if self._boot_cb.isChecked():
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            content = (
                "[Desktop Entry]\n"
                "Name=GameMode\n"
                "Comment=KDE Game Mode\n"
                "Exec=python3 ~/.local/share/gamemode/gamemode/main.py\n"
                "Icon=~/.local/share/gamemode/gamemode/resources/icon.svg\n"
                "Terminal=false\n"
                "Type=Application\n"
                "Categories=Game;Utility;\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            with open(dst, "w") as f:
                f.write(content)
        else:
            try:
                os.remove(dst)
            except FileNotFoundError:
                pass
