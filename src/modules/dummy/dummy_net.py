import random
from typing import Optional
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.ui.style import COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY


class DummyNetModule(BaseModule):
    module_id = "dummy_net"
    name = "Network Monitor (Dummy)"
    description = "Simula velocidad de subida y bajada de red"
    version = "1.0.0"
    default_interval_ms = 2000
    preferred_width = 200

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("NET:")
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        self.label = QLabel("↓ 0 KB/s ↑ 0 KB/s")
        self.label.setFixedWidth(130)
        self.label.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.label)

        return container

    def update_data(self) -> None:
        dl_kb = random.randint(12, 1450)
        ul_kb = random.randint(5, 320)
        self.label.setText(f"↓ {dl_kb} KB/s  ↑ {ul_kb} KB/s")
        self.set_status(ModuleStatus.NORMAL)
