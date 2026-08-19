from abc import ABCMeta, abstractmethod
from enum import Enum, auto
from typing import Any, Dict, Optional

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from src.core.logger import get_logger
from src.ui.style import (
    COLOR_BG_CARD,
    COLOR_BORDER,
    COLOR_STATUS_CRITICAL,
    COLOR_STATUS_ERROR,
    COLOR_STATUS_NORMAL,
    COLOR_STATUS_WARNING,
    COLOR_TEXT_PRIMARY,
    QSS_MODULE_CARD,
)


class QABCMeta(type(QObject), ABCMeta):
    """Combined metaclass resolving QObject and ABCMeta inheritance."""
    pass


class ModuleStatus(Enum):
    NORMAL = auto()
    WARNING = auto()
    CRITICAL = auto()
    ERROR = auto()


class ModuleCardContainer(QFrame):
    """Outer card wrapper for module widgets providing hover effects and error indicators."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("ModuleCard")
        self.setStyleSheet(QSS_MODULE_CARD)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(6, 2, 6, 2)
        self.layout.setSpacing(6)

        # Status badge dot
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(f"color: {COLOR_STATUS_NORMAL}; font-size: 10px;")
        self.layout.addWidget(self.status_dot)

        self.content_widget: Optional[QWidget] = None

    def set_content_widget(self, widget: QWidget) -> None:
        if self.content_widget:
            self.layout.removeWidget(self.content_widget)
            self.content_widget.deleteLater()
        self.content_widget = widget
        self.layout.addWidget(widget)

    def set_status_visual(self, status: ModuleStatus, error_msg: Optional[str] = None) -> None:
        if status == ModuleStatus.NORMAL:
            self.status_dot.setText("●")
            self.status_dot.setStyleSheet(f"color: {COLOR_STATUS_NORMAL}; font-size: 10px;")
            self.setToolTip("")
            self.setProperty("error", False)
        elif status == ModuleStatus.WARNING:
            self.status_dot.setText("▲")
            self.status_dot.setStyleSheet(f"color: {COLOR_STATUS_WARNING}; font-size: 10px;")
            self.setToolTip("Advertencia")
            self.setProperty("error", False)
        elif status == ModuleStatus.CRITICAL:
            self.status_dot.setText("⚠")
            self.status_dot.setStyleSheet(f"color: {COLOR_STATUS_CRITICAL}; font-size: 11px; font-weight: bold;")
            self.setToolTip("Estado Crítico")
            self.setProperty("error", False)
        elif status == ModuleStatus.ERROR:
            self.status_dot.setText("✖")
            self.status_dot.setStyleSheet(f"color: {COLOR_STATUS_ERROR}; font-size: 11px; font-weight: bold;")
            self.setToolTip(f"Error en módulo: {error_msg or 'Excepción no controlada'}")
            self.setProperty("error", True)

        self.style().unpolish(self)
        self.style().polish(self)


class BaseModule(QObject, metaclass=QABCMeta):
    """Abstract Base Class contract for all bar modules."""

    status_changed = Signal(object)  # Emits ModuleStatus
    module_config_changed = Signal(str, dict)

    module_id: str = "base_module"
    name: str = "Base Module"
    description: str = "Base module contract"
    version: str = "1.0.0"
    author: str = "Cinnamon Monitor Bar Team"
    default_interval_ms: int = 1000  # Default refresh rate: 1s
    preferred_width: int = 140       # Default preferred module width in pixels

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__()
        self.logger = get_logger()
        self.config: Dict[str, Any] = config or {}
        self.status: ModuleStatus = ModuleStatus.NORMAL
        self.last_error: Optional[str] = None

        self.card_container: Optional[ModuleCardContainer] = None
        self.widget: Optional[QWidget] = None

        # Module update timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._safe_update_data)
        self.update_interval_ms = self.config.get("interval_ms", self.default_interval_ms)

    def get_preferred_width(self) -> int:
        """Returns the module's preferred width, respecting any custom config override."""
        return self.config.get("width", self.preferred_width)

    def init_module(self) -> None:
        """Called once when module is loaded/activated."""
        pass

    def populate_context_menu(self, menu) -> None:
        """Subclasses override this to add module-specific right-click context menu actions."""
        pass

    @abstractmethod
    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        """Factory method to construct the module's Qt visual widget."""
        pass

    @abstractmethod
    def update_data(self) -> None:
        """Periodic data collection and UI update logic implemented by concrete subclass."""
        pass

    def get_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        """Returns the module card container widget."""
        if not self.card_container:
            self.card_container = ModuleCardContainer(parent)
            self.widget = self.create_widget(self.card_container)
            self.card_container.set_content_widget(self.widget)
            self._safe_update_data()

        return self.card_container

    def start_timer(self) -> None:
        """Starts the periodic update timer."""
        if self.update_interval_ms > 0 and not self.timer.isActive():
            self.timer.start(self.update_interval_ms)

    def stop_timer(self) -> None:
        """Stops the periodic update timer."""
        if self.timer.isActive():
            self.timer.stop()

    def set_status(self, status: ModuleStatus, error_msg: Optional[str] = None) -> None:
        """Sets module status and updates visual badge."""
        self.status = status
        self.last_error = error_msg
        if self.card_container:
            self.card_container.set_status_visual(status, error_msg)
        self.status_changed.emit(status)

    def _safe_update_data(self) -> None:
        """Error isolation boundary wrapping update_data() execution."""
        try:
            self.update_data()
            if self.status == ModuleStatus.ERROR:
                self.set_status(ModuleStatus.NORMAL)
        except Exception as e:
            err_msg = str(e)
            self.logger.error(
                "Unhandled exception in module '%s' (%s): %s",
                self.name,
                self.module_id,
                err_msg,
                exc_info=True,
            )
            self.set_status(ModuleStatus.ERROR, error_msg=err_msg)

    def get_config(self) -> Dict[str, Any]:
        """Returns custom configuration dict for persistence."""
        return self.config

    def set_config(self, config: Dict[str, Any]) -> None:
        """Updates custom configuration dict."""
        self.config = config
        if "interval_ms" in config:
            self.update_interval_ms = config["interval_ms"]
            if self.timer.isActive():
                self.timer.setInterval(self.update_interval_ms)

    def persist_config(self) -> None:
        """Requests that the layout manager persist this module's configuration."""
        self.module_config_changed.emit(self.module_id, dict(self.config))

    def cleanup(self) -> None:
        """Cleanup resources, stop timers, close sockets/threads."""
        self.stop_timer()
        if self.card_container:
            self.card_container.deleteLater()
            self.card_container = None
        self.widget = None
