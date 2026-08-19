import random
from typing import Optional
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.ui.style import COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY


class DummyRamModule(BaseModule):
    module_id = "dummy_ram"
    name = "RAM Monitor (Dummy)"
    description = "Simula consumo de memoria RAM"
    version = "1.0.0"
    default_interval_ms = 2000
    preferred_width = 180

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("RAM:")
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        self.label = QLabel("0.0 / 16.0 GB")
        self.label.setFixedWidth(90)
        self.label.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.label)

        return container

    def update_data(self) -> None:
        used_gb = round(random.uniform(4.5, 12.2), 1)
        self.label.setText(f"{used_gb} / 16.0 GB")

        if used_gb > 14.0:
            self.set_status(ModuleStatus.CRITICAL)
        elif used_gb > 11.0:
            self.set_status(ModuleStatus.WARNING)
        else:
            self.set_status(ModuleStatus.NORMAL)
