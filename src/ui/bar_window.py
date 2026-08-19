from PySide6.QtCore import QEvent, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QMouseEvent, QPaintEvent, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.core.config import ConfigManager
from src.core.logger import get_logger
from src.core.x11_strut import X11StrutManager
from src.ui.style import COLOR_ACCENT_CYAN, COLOR_BG_DARK, COLOR_TEXT_MUTED, COLOR_TEXT_PRIMARY


RESIZE_HANDLE_HEIGHT = 6  # Pixels at bottom edge to trigger height resize


class BarWindow(QWidget):
    """Main horizontal top dock panel window."""

    height_changed_signal = Signal(int)

    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.logger = get_logger()
        self.config_manager = config_manager
        self.strut_manager = X11StrutManager()

        # Resizing state
        self._is_resizing = False
        self._drag_start_y = 0
        self._initial_height = 0

        # Window Flags & Attributes for Frameless Top Dock
        self.setWindowFlags(
            Qt.Window
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        # Context Menu callback placeholder
        self.context_menu_callback = None

        # Container Layout
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(10, 2, 10, 2)
        self.main_layout.setSpacing(8)

        # Connect configuration signals
        self.config_manager.height_changed.connect(self._on_config_height_changed)
        self.config_manager.monitor_changed.connect(self._on_config_monitor_changed)
        self.config_manager.transparency_changed.connect(self.update)

        # Initial geometry & X11 Struts setup
        self.reposition_and_resize()

    def reposition_and_resize(self) -> None:
        """Positions window spanning the selected monitor and updates X11 EWMH struts."""
        screens = QGuiApplication.screens()
        if not screens:
            self.logger.warning("No screens detected by QGuiApplication")
            return

        target_idx = self.config_manager.monitor_index
        if target_idx < 0 or target_idx >= len(screens):
            target_idx = 0
            self.config_manager.monitor_index = 0

        screen = screens[target_idx]
        geo: QRect = screen.geometry()

        desired_height = self.config_manager.height
        x = geo.x()
        y = geo.y()
        width = geo.width()

        # Clear rigid min/max size limits before applying new height
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)

        self.setGeometry(x, y, width, desired_height)
        self.setFixedSize(width, desired_height)

        # Apply X11 EWMH Dock properties & Desktop Strut reservation
        win_id = int(self.winId())
        if win_id > 1:
            self.strut_manager.set_dock_and_strut(
                win_id=win_id,
                bar_height=desired_height,
                screen_x=x,
                screen_y=y,
                screen_width=width,
                screen_height=geo.height(),
            )

    def paintEvent(self, event: QPaintEvent) -> None:
        """Paints semi-transparent dark background and bottom accent border if unlocked."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Background color with transparency
        alpha = int(255 * self.config_manager.transparency)
        bg_color = QColor(COLOR_BG_DARK)
        bg_color.setAlpha(alpha)

        rect = self.rect()
        painter.fillRect(rect, bg_color)

        # If unlocked, draw subtle cyan bottom resize border
        if not self.config_manager.is_locked:
            painter.setPen(QColor(COLOR_ACCENT_CYAN))
            painter.drawLine(rect.bottomLeft(), rect.bottomRight())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Handles mouse press for height resizing or context menu."""
        if event.button() == Qt.RightButton:
            if self.context_menu_callback:
                self.context_menu_callback(event.globalPosition().toPoint())
            return

        if event.button() == Qt.LeftButton and not self.config_manager.is_locked:
            if event.position().y() >= self.height() - RESIZE_HANDLE_HEIGHT:
                self._is_resizing = True
                self._drag_start_y = event.globalPosition().y()
                self._initial_height = self.height()
                self.grabMouse()
                event.accept()
                return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Handles cursor shape updates and active height dragging."""
        if not self.config_manager.is_locked:
            # Check hover over bottom edge
            if event.position().y() >= self.height() - RESIZE_HANDLE_HEIGHT or self._is_resizing:
                self.setCursor(QCursor(Qt.SizeVerCursor))
            else:
                self.setCursor(QCursor(Qt.ArrowCursor))

            if self._is_resizing:
                delta_y = event.globalPosition().y() - self._drag_start_y
                new_height = int(self._initial_height + delta_y)

                min_h = self.config_manager.min_height
                max_h = self.config_manager.max_height
                clamped_height = max(min_h, min(max_h, new_height))

                if clamped_height != self.height():
                    self.setFixedHeight(clamped_height)
                    self.reposition_and_resize()

                event.accept()
                return
        else:
            self.setCursor(QCursor(Qt.ArrowCursor))

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Finalizes height dragging and persists new height value."""
        if event.button() == Qt.LeftButton and self._is_resizing:
            self._is_resizing = False
            self.releaseMouse()
            self.setCursor(QCursor(Qt.ArrowCursor))

            # Persist newly dragged height
            final_height = self.height()
            self.config_manager.height = final_height
            self.reposition_and_resize()
            event.accept()
            return

        super().mouseReleaseEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Reset cursor on leave."""
        if not self._is_resizing:
            self.setCursor(QCursor(Qt.ArrowCursor))
        super().leaveEvent(event)

    def _on_config_height_changed(self, new_height: int) -> None:
        self.reposition_and_resize()

    def _on_config_monitor_changed(self, new_monitor_idx: int) -> None:
        self.reposition_and_resize()
