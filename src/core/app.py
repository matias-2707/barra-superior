import signal
import sys
from typing import Optional

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import QApplication

from src.core.config import ConfigManager
from src.core.logger import get_logger, setup_logger
from src.modules import register_default_modules
from src.ui.bar_window import BarWindow
from src.ui.context_menu import BarContextMenu
from src.ui.dialogs.about_dialog import AboutDialog
from src.ui.dialogs.module_manager_dialog import ModuleManagerDialog
from src.ui.dialogs.settings_dialog import SettingsDialog
from src.ui.layout_manager import ModuleLayoutManager


class CinnamonBarApp(QApplication):
    """Main Application Controller for Cinnamon Status Bar."""

    def __init__(self, sys_argv: list, debug: bool = False):
        super().__init__(sys_argv)
        self.logger = setup_logger(debug=debug)
        self.logger.info("Initializing Cinnamon Status Bar Application...")

        # Enable high-DPI scaling
        self.setApplicationName("Cinnamon Monitor Bar")
        self.setOrganizationName("CinnamonBar")

        # 1. Config Manager
        self.config_manager = ConfigManager()

        # 2. Module Registry setup
        register_default_modules()

        # 3. Bar Shell Window
        self.bar_window = BarWindow(self.config_manager)

        # 4. Module Layout Manager
        self.layout_manager = ModuleLayoutManager(
            config_manager=self.config_manager, parent=self.bar_window
        )
        self.bar_window.main_layout.addWidget(self.layout_manager)

        # 5. Connect Context Menu Callbacks
        self.bar_window.context_menu_callback = self._show_context_menu
        self.layout_manager.bar_context_menu_callback = self._show_context_menu

        # UNIX Signal Handling (Ctrl+C, SIGTERM)
        self._setup_signal_handling()

        # Active dialog tracking
        self._active_dialog: Optional[object] = None

    def _show_context_menu(self, global_pos: QPoint) -> None:
        """Opens contextual right-click menu at mouse cursor position."""
        menu = BarContextMenu(
            parent=self.bar_window,
            config_manager=self.config_manager,
            on_open_modules=self.open_module_manager,
            on_open_settings=self.open_settings,
            on_open_about=self.open_about,
            on_quit=self.quit_app,
        )
        menu.exec(global_pos)

    def open_module_manager(self) -> None:
        """Opens Module Manager dialog modal."""
        dlg = ModuleManagerDialog(self.bar_window, self.config_manager)
        self._active_dialog = dlg
        dlg.exec()
        self._active_dialog = None

    def open_settings(self) -> None:
        """Opens Settings dialog modal."""
        dlg = SettingsDialog(self.bar_window, self.config_manager)
        self._active_dialog = dlg
        dlg.exec()
        self._active_dialog = None

    def open_about(self) -> None:
        """Opens About dialog modal."""
        dlg = AboutDialog(self.bar_window)
        self._active_dialog = dlg
        dlg.exec()
        self._active_dialog = None

    def quit_app(self) -> None:
        """Gracefully terminates application."""
        self.logger.info("Quitting Cinnamon Status Bar...")
        self.quit()

    def _setup_signal_handling(self) -> None:
        """Allows Python signal handlers (SIGINT/SIGTERM) to execute inside Qt main loop."""
        self.signal_timer = QTimer(self)
        self.signal_timer.start(500)
        self.signal_timer.timeout.connect(lambda: None)  # Keeps Python interpreter tick alive

        def handle_signal(signum, frame):
            self.logger.info("Signal %s received. Exiting...", signum)
            self.quit_app()

        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)
