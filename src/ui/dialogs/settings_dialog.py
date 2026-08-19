from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.core.autostart import AutostartManager
from src.core.config import ConfigManager
from src.ui.style import QSS_DIALOG


class SettingsDialog(QDialog):
    """Bar Configuration and Preferences Dialog."""

    def __init__(self, parent: QWidget, config_manager: ConfigManager):
        super().__init__(parent)
        self.config_manager = config_manager
        self.autostart_manager = AutostartManager()

        self.setWindowTitle("Configuración de la Barra")
        self.setFixedWidth(420)
        self.setStyleSheet(QSS_DIALOG)

        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        form = QFormLayout()
        form.setSpacing(12)

        # 1. Monitor Selection
        self.monitor_combo = QComboBox()
        screens = QGuiApplication.screens()
        for idx, screen in enumerate(screens):
            name = screen.name()
            geo = screen.geometry()
            is_primary = screen == QGuiApplication.primaryScreen()
            label = f"Monitor {idx + 1}: {name} ({geo.width()}x{geo.height()})"
            if is_primary:
                label += " [Principal]"
            self.monitor_combo.addItem(label, idx)

        current_mon = self.config_manager.monitor_index
        if 0 <= current_mon < len(screens):
            self.monitor_combo.setCurrentIndex(current_mon)
        form.addRow("Monitor:", self.monitor_combo)

        # 2. Height Slider & Label
        height_box = QHBoxLayout()
        self.height_slider = QSlider(Qt.Horizontal)
        self.height_slider.setRange(self.config_manager.min_height, self.config_manager.max_height)
        self.height_slider.setValue(self.config_manager.height)

        self.height_val_label = QLabel(f"{self.config_manager.height} px")
        self.height_val_label.setFixedWidth(50)
        self.height_slider.valueChanged.connect(
            lambda v: self.height_val_label.setText(f"{v} px")
        )

        height_box.addWidget(self.height_slider)
        height_box.addWidget(self.height_val_label)
        form.addRow("Altura de barra:", height_box)

        # 3. Transparency Slider & Label
        trans_box = QHBoxLayout()
        self.trans_slider = QSlider(Qt.Horizontal)
        self.trans_slider.setRange(10, 100)
        curr_trans_pct = int(self.config_manager.transparency * 100)
        self.trans_slider.setValue(curr_trans_pct)

        self.trans_val_label = QLabel(f"{curr_trans_pct}%")
        self.trans_val_label.setFixedWidth(50)
        self.trans_slider.valueChanged.connect(
            lambda v: self.trans_val_label.setText(f"{v}%")
        )

        trans_box.addWidget(self.trans_slider)
        trans_box.addWidget(self.trans_val_label)
        form.addRow("Transparencia:", trans_box)

        # 4. Autostart Checkbox
        self.autostart_cb = QCheckBox("Iniciar automáticamente con la sesión de Linux")
        self.autostart_cb.setChecked(self.autostart_manager.is_autostart_enabled())
        form.addRow("", self.autostart_cb)

        layout.addLayout(form)

        # Buttons
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Guardar")
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save_and_close)

        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)

    def _save_and_close(self) -> None:
        # Save Monitor choice
        selected_mon_idx = self.monitor_combo.currentData()
        if selected_mon_idx is not None:
            self.config_manager.monitor_index = selected_mon_idx

        # Save Height
        self.config_manager.height = self.height_slider.value()

        # Save Transparency
        trans_float = self.trans_slider.value() / 100.0
        self.config_manager.transparency = trans_float

        # Save Autostart
        enable_autostart = self.autostart_cb.isChecked()
        self.autostart_manager.set_autostart(enable_autostart)
        self.config_manager.autostart = enable_autostart

        self.accept()
