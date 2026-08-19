from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from src.ui.style import COLOR_ACCENT_CYAN, COLOR_TEXT_MUTED, QSS_DIALOG


class AboutDialog(QDialog):
    """About & Architecture Info Dialog."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setWindowTitle("Acerca de — Cinnamon Monitor Bar")
        self.setFixedWidth(440)
        self.setStyleSheet(QSS_DIALOG)

        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        title_label = QLabel("🚀 Cinnamon Monitor Bar")
        title_label.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {COLOR_ACCENT_CYAN};")
        layout.addWidget(title_label)

        sub_title = QLabel("Plataforma de Monitorización Modular para Linux Mint Cinnamon")
        sub_title.setStyleSheet("font-size: 13px; font-weight: 500;")
        layout.addWidget(sub_title)

        desc = QLabel(
            "Esta aplicación actúa como una barra horizontal superior integrada con el "
            "gestor de ventanas X11/EWMH de Linux Mint Cinnamon. "
            "Proporciona un contenedor ligero, reactivo y modular para widgets independientes.\n\n"
            "• Versión: 1.0.0 (Fase 1 — Core & Infrastructure)\n"
            "• Framework: Python 3 + PySide6 (Qt 6)\n"
            "• Permisos: Usuario normal (sin privilegios root)"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 12px; line-height: 1.4;")
        layout.addWidget(desc)

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_close = QPushButton("Cerrar")
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)

        layout.addLayout(btn_box)
