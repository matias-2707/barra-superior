import random
from typing import Optional
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.ui.style import COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY


class DummyGpuModule(BaseModule):
    module_id = "dummy_gpu"
    name = "GPU Monitor (Dummy)"
    description = "Simula uso y temperatura de GPU"
    version = "1.0.0"
    default_interval_ms = 2000
    preferred_width = 180

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("GPU:")
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        self.label = QLabel("0% | 0°C")
        self.label.setFixedWidth(80)
        self.label.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.label)

        return container

    def update_data(self) -> None:
        usage = random.randint(5, 75)
        temp = random.randint(42, 68)
        self.label.setText(f"{usage}% | {temp}°C")

        if temp > 80:
            self.set_status(ModuleStatus.CRITICAL)
        elif temp > 65:
            self.set_status(ModuleStatus.WARNING)
        else:
            self.set_status(ModuleStatus.NORMAL)
