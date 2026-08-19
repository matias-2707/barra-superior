from typing import List
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.config import ConfigManager
from src.modules.module_registry import ModuleRegistry
from src.ui.style import QSS_DIALOG


class ModuleManagerDialog(QDialog):
    """Dialog to enable, disable, and reorder status bar modules."""

    def __init__(self, parent: QWidget, config_manager: ConfigManager):
        super().__init__(parent)
        self.config_manager = config_manager
        self.registry = ModuleRegistry()

        self.setWindowTitle("Gestión de Módulos")
        self.setFixedWidth(460)
        self.setFixedHeight(380)
        self.setStyleSheet(QSS_DIALOG)

        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header_label = QLabel("Seleccione y ordene los módulos activos para la barra:")
        layout.addWidget(header_label)

        content_layout = QHBoxLayout()

        # List Widget of Modules
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("QListWidget { font-size: 13px; }")

        all_ids = self.registry.get_available_module_ids()
        active_ids = self.config_manager.active_modules

        # Order active IDs first, then inactive IDs
        ordered_ids = [m for m in active_ids if m in all_ids]
        for m in all_ids:
            if m not in ordered_ids:
                ordered_ids.append(m)

        for mod_id in ordered_ids:
            cls_obj = self.registry.get_module_class(mod_id)
            if not cls_obj:
                continue

            item = QListWidgetItem(self.list_widget)
            item.setText(f"{cls_obj.name} — {cls_obj.description}")
            item.setData(Qt.UserRole, mod_id)

            if mod_id in active_ids:
                item.setCheckState(Qt.Checked)
            else:
                item.setCheckState(Qt.Unchecked)

        content_layout.addWidget(self.list_widget)

        # Move Up / Move Down Button Controls
        btn_vbox = QVBoxLayout()
        btn_vbox.setSpacing(8)

        self.btn_up = QPushButton("▲ Subir")
        self.btn_up.clicked.connect(self._move_up)

        self.btn_down = QPushButton("▼ Bajar")
        self.btn_down.clicked.connect(self._move_down)

        btn_vbox.addWidget(self.btn_up)
        btn_vbox.addWidget(self.btn_down)
        btn_vbox.addStretch()

        content_layout.addLayout(btn_vbox)
        layout.addLayout(content_layout)

        # Action Buttons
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

    def _move_up(self) -> None:
        curr_row = self.list_widget.currentRow()
        if curr_row > 0:
            item = self.list_widget.takeItem(curr_row)
            self.list_widget.insertItem(curr_row - 1, item)
            self.list_widget.setCurrentRow(curr_row - 1)

    def _move_down(self) -> None:
        curr_row = self.list_widget.currentRow()
        if 0 <= curr_row < self.list_widget.count() - 1:
            item = self.list_widget.takeItem(curr_row)
            self.list_widget.insertItem(curr_row + 1, item)
            self.list_widget.setCurrentRow(curr_row + 1)

    def _save_and_close(self) -> None:
        new_active: List[str] = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            mod_id = item.data(Qt.UserRole)
            if item.checkState() == Qt.Checked:
                new_active.append(mod_id)

        self.config_manager.active_modules = new_active
        self.accept()
