from typing import Callable, Optional
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction, QCursor
from PySide6.QtWidgets import QMenu, QWidget

from src.core.config import ConfigManager
from src.ui.style import QSS_CONTEXT_MENU


class BarContextMenu(QMenu):
    """Contextual menu triggered by right-clicking on the top bar."""

    def __init__(
        self,
        parent: QWidget,
        config_manager: ConfigManager,
        on_open_modules: Optional[Callable[[], None]] = None,
        on_open_settings: Optional[Callable[[], None]] = None,
        on_open_about: Optional[Callable[[], None]] = None,
        on_quit: Optional[Callable[[], None]] = None,
    ):
        super().__init__(parent)
        self.config_manager = config_manager
        self.on_open_modules = on_open_modules
        self.on_open_settings = on_open_settings
        self.on_open_about = on_open_about
        self.on_quit = on_quit

        self.setStyleSheet(QSS_CONTEXT_MENU)

        self._build_menu()

    def _build_menu(self) -> None:
        self.clear()

        # 1. Lock / Unlock Action
        is_locked = self.config_manager.is_locked
        lock_text = "🔒 Bloquear barra" if not is_locked else "🔓 Desbloquear barra"
        self.lock_action = QAction(lock_text, self)
        self.lock_action.setCheckable(True)
        self.lock_action.setChecked(is_locked)
        self.lock_action.triggered.connect(self._toggle_lock)
        self.addAction(self.lock_action)

        self.addSeparator()

        # 2. Modules... Action
        self.modules_action = QAction("🧩 Módulos...", self)
        if self.on_open_modules:
            self.modules_action.triggered.connect(self.on_open_modules)
        self.addAction(self.modules_action)

        # 3. Settings... Action
        self.settings_action = QAction("⚙️ Configuración...", self)
        if self.on_open_settings:
            self.settings_action.triggered.connect(self.on_open_settings)
        self.addAction(self.settings_action)

        # 4. Transparency Submenu
        transparency_menu = self.addMenu("👁️ Transparencia")
        presets = [
            ("100% (Opaca)", 1.0),
            ("90% (Predeterminada)", 0.90),
            ("75%", 0.75),
            ("50%", 0.50),
            ("25% (Alta transparencia)", 0.25),
        ]
        current_trans = self.config_manager.transparency
        for label, val in presets:
            act = QAction(label, transparency_menu)
            act.setCheckable(True)
            if abs(current_trans - val) < 0.05:
                act.setChecked(True)
            act.triggered.connect(lambda checked, v=val: self._set_transparency(v))
            transparency_menu.addAction(act)

        self.addSeparator()

        # 5. Reset Configuration Action
        self.reset_action = QAction("🔄 Restaurar configuración", self)
        self.reset_action.triggered.connect(self.config_manager.reset_defaults)
        self.addAction(self.reset_action)

        # 6. About Action
        self.about_action = QAction("ℹ️ Acerca de", self)
        if self.on_open_about:
            self.about_action.triggered.connect(self.on_open_about)
        self.addAction(self.about_action)

        self.addSeparator()

        # 7. Quit Action
        self.quit_action = QAction("❌ Salir", self)
        if self.on_quit:
            self.quit_action.triggered.connect(self.on_quit)
        self.addAction(self.quit_action)

    def _toggle_lock(self, checked: bool) -> None:
        self.config_manager.is_locked = not self.config_manager.is_locked

    def _set_transparency(self, val: float) -> None:
        self.config_manager.transparency = val
