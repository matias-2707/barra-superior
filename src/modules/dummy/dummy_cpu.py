import random
from typing import Optional
from PySide6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.ui.style import COLOR_ACCENT_CYAN, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY


class DummyCpuModule(BaseModule):
    module_id = "dummy_cpu"
    name = "CPU Monitor (Dummy)"
    description = "Simula el porcentaje de uso de CPU"
    version = "1.0.0"
    default_interval_ms = 800  # Refresh every 800ms
    preferred_width = 180

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("CPU:")
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        self.val_label = QLabel("0%")
        self.val_label.setFixedWidth(36)
        self.val_label.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.val_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setFixedSize(40, 8)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(
            f"QProgressBar {{ background: #1E293B; border-radius: 4px; border: none; }}"
            f"QProgressBar::chunk {{ background: {COLOR_ACCENT_CYAN}; border-radius: 4px; }}"
        )
        layout.addWidget(self.progress)

        return container

    def update_data(self) -> None:
        usage = random.randint(12, 85)
        self.val_label.setText(f"{usage}%")
        self.progress.setValue(usage)

        if usage > 80:
            self.set_status(ModuleStatus.CRITICAL)
        elif usage > 60:
            self.set_status(ModuleStatus.WARNING)
        else:
            self.set_status(ModuleStatus.NORMAL)
