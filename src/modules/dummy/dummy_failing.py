import random
from typing import Optional
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.ui.style import COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY


class DummyFailingModule(BaseModule):
    """Test module designed to simulate periodic runtime exceptions to verify robust error isolation."""

    module_id = "dummy_failing"
    name = "Failing Module (Test Error Isolation)"
    description = "Módulo de prueba que lanza excepciones para comprobar el aislamiento de errores"
    version = "1.0.0"
    default_interval_ms = 1500
    preferred_width = 110

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("TEST:")
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        self.label = QLabel("OK")
        self.label.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.label)

        return container

    def update_data(self) -> None:
        # 50% chance of throwing a simulated hardware / IO exception
        if random.choice([True, False]):
            raise RuntimeError("Simulated sensor IO failure or network timeout!")
        self.label.setText("OK")
        self.set_status(ModuleStatus.NORMAL)
