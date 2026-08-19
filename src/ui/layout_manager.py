from typing import List, Optional
from PySide6.QtCore import QMimeData, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QDragEnterEvent, QDragMoveEvent, QDropEvent, QMouseEvent, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QWidget

from src.core.config import ConfigManager
from src.core.logger import get_logger
from src.modules.base_module import BaseModule
from src.modules.module_registry import ModuleRegistry
from src.ui.style import COLOR_ACCENT_CYAN, COLOR_BG_CARD


class DraggableModuleWrapper(QFrame):
    """Wrapper container widget handling mouse drag initiation for module widgets."""

    def __init__(self, module_id: str, module_instance: BaseModule, is_locked_fn, parent_layout_manager=None, parent=None):
        super().__init__(parent)
        self.module_id = module_id
        self.module_instance = module_instance
        self.is_locked_fn = is_locked_fn
        self.parent_layout_manager = parent_layout_manager

        self.setAcceptDrops(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        widget = module_instance.get_widget(self)
        layout.addWidget(widget)

        # Enforce fixed width managed by ModuleLayoutManager
        pref_width = module_instance.get_preferred_width()
        self.setFixedWidth(pref_width)

        self._drag_start_pos: Optional[QPoint] = None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.RightButton:
            self._show_module_context_menu(event.globalPosition().toPoint())
            event.accept()
            return
        if event.button() == Qt.LeftButton and not self.is_locked_fn():
            self._drag_start_pos = event.position().toPoint()
        super().mousePressEvent(event)

    def _show_module_context_menu(self, global_pos: QPoint) -> None:
        from PySide6.QtGui import QAction
        from PySide6.QtWidgets import QMenu
        from src.ui.style import QSS_CONTEXT_MENU

        menu = QMenu(self)
        menu.setStyleSheet(QSS_CONTEXT_MENU)

        # Header with Module Name
        title_act = QAction(f"🧩 {self.module_instance.name}", menu)
        title_act.setEnabled(False)
        menu.addAction(title_act)
        menu.addSeparator()

        # Custom actions from module
        self.module_instance.populate_context_menu(menu)

        # Remove module action
        menu.addSeparator()
        act_remove = QAction("❌ Quitar de la barra", menu)
        act_remove.triggered.connect(self._remove_module_from_bar)
        menu.addAction(act_remove)

        # General bar options fallback
        menu.addSeparator()
        act_bar_cfg = QAction("📊 Configuración de la barra...", menu)
        if self.parent_layout_manager and getattr(self.parent_layout_manager, "bar_context_menu_callback", None):
            act_bar_cfg.triggered.connect(lambda: self.parent_layout_manager.bar_context_menu_callback(global_pos))
        menu.addAction(act_bar_cfg)

        menu.exec(global_pos)

    def _remove_module_from_bar(self) -> None:
        if self.parent_layout_manager:
            active_list = list(self.parent_layout_manager.config_manager.active_modules)
            if self.module_id in active_list:
                active_list.remove(self.module_id)
                self.parent_layout_manager.config_manager.active_modules = active_list

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.LeftButton and self._drag_start_pos and not self.is_locked_fn():
            dist = (event.position().toPoint() - self._drag_start_pos).manhattanLength()
            if dist >= 10:  # Drag threshold
                drag = QDrag(self)
                mime = QMimeData()
                mime.setText(f"cinnamon_bar_module:{self.module_id}")
                drag.setMimeData(mime)

                # Render drag visual pixmap preview
                pixmap = self.grab()
                drag.setPixmap(pixmap)
                drag.setHotSpot(event.position().toPoint())

                drag.exec(Qt.MoveAction)
                self._drag_start_pos = None
                return
        super().mouseMoveEvent(event)


class ModuleLayoutManager(QWidget):
    """Horizontal modular container widget supporting interactive drag-and-drop module reordering."""

    order_changed = Signal(list)

    def __init__(self, config_manager: ConfigManager, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.logger = get_logger()
        self.config_manager = config_manager
        self.registry = ModuleRegistry()

        self.setAcceptDrops(True)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(8)

        # Drag insertion indicator index
        self._drop_insert_index: Optional[int] = None

        # Connect configuration signals
        self.config_manager.modules_changed.connect(self.reload_modules)
        self.config_manager.lock_changed.connect(self.update)

        self.reload_modules()

    def reload_modules(self) -> None:
        """Rebuilds the order while preserving active widgets and cleaning removed modules."""
        active_ids = self.config_manager.active_modules

        # A wrapper owns the module card in Qt's parent-child tree.  Detach cards
        # for still-active modules before deleting their old wrappers; otherwise a
        # layout refresh destroys their widgets while their timers keep running.
        while self.layout.count() > 0:
            item = self.layout.takeAt(0)
            wrapper = item.widget()
            if not wrapper:
                continue  # trailing layout spacer

            if isinstance(wrapper, DraggableModuleWrapper):
                wrapper_layout = wrapper.layout()
                card_item = wrapper_layout.takeAt(0) if wrapper_layout else None
                card = card_item.widget() if card_item else None
                if card:
                    card.setParent(None)

                if wrapper.module_id not in active_ids:
                    self.registry.remove_instance(wrapper.module_id)

            wrapper.deleteLater()

        self.logger.info("Loading active modules layout: %s", active_ids)

        for mod_id in active_ids:
            mod_cfg = self.config_manager.get_module_config(mod_id)
            instance = self.registry.get_module_instance(mod_id, config=mod_cfg)
            if instance:
                # Module settings are owned by the module, but persisted by the bar.
                # Connect once because instances are retained by the registry between reloads.
                if not getattr(instance, "_config_persistence_connected", False):
                    instance.module_config_changed.connect(self._persist_module_config)
                    instance._config_persistence_connected = True
                wrapper = DraggableModuleWrapper(
                    module_id=mod_id,
                    module_instance=instance,
                    is_locked_fn=lambda: self.config_manager.is_locked,
                    parent_layout_manager=self,
                    parent=self,
                )
                self.layout.addWidget(wrapper)
                instance.start_timer()

        # Add flexible trailing spacer
        self.layout.addStretch()

    def _persist_module_config(self, module_id: str, config: dict) -> None:
        """Stores module-owned settings without forcing a visual layout reload."""
        self.config_manager.set_module_config(module_id, config)

    # --- Drag & Drop Events ---

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if not self.config_manager.is_locked and event.mimeData().hasText():
            if event.mimeData().text().startswith("cinnamon_bar_module:"):
                event.acceptProposedAction()
                self._update_insert_index(event.position().toPoint())
                return
        event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if not self.config_manager.is_locked and event.mimeData().hasText():
            if event.mimeData().text().startswith("cinnamon_bar_module:"):
                event.acceptProposedAction()
                self._update_insert_index(event.position().toPoint())
                return
        event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self._drop_insert_index = None
        self.update()
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        if self.config_manager.is_locked:
            event.ignore()
            return

        text = event.mimeData().text()
        if text.startswith("cinnamon_bar_module:"):
            dragged_id = text.split(":", 1)[1]
            active_ids = list(self.config_manager.active_modules)

            if dragged_id in active_ids:
                active_ids.remove(dragged_id)
                insert_idx = self._drop_insert_index
                if insert_idx is None:
                    insert_idx = len(active_ids)
                insert_idx = min(insert_idx, len(active_ids))

                active_ids.insert(insert_idx, dragged_id)
                self.logger.info("Reordered modules via drag & drop: %s", active_ids)

                self._drop_insert_index = None
                self.config_manager.active_modules = active_ids
                event.acceptProposedAction()
                self.update()
                return

        event.ignore()

    def _update_insert_index(self, pos: QPoint) -> None:
        """Calculates horizontal layout drop insertion index based on cursor X position."""
        target_x = pos.x()
        new_index = 0

        for i in range(self.layout.count()):
            item = self.layout.itemAt(i)
            widget = item.widget()
            if widget:
                center_x = widget.geometry().center().x()
                if target_x > center_x:
                    new_index = i + 1

        if self._drop_insert_index != new_index:
            self._drop_insert_index = new_index
            self.update()

    def paintEvent(self, event) -> None:
        """Paints drag insertion line indicator when dragging a module."""
        super().paintEvent(event)
        if self._drop_insert_index is not None and not self.config_manager.is_locked:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QColor(COLOR_ACCENT_CYAN))

            # Determine indicator X coordinate
            if self._drop_insert_index < self.layout.count():
                item = self.layout.itemAt(self._drop_insert_index)
                if item and item.widget():
                    x = item.widget().geometry().left() - 4
                else:
                    x = self.rect().right() - 4
            else:
                x = self.rect().right() - 4

            rect = self.rect()
            painter.drawLine(x, rect.top() + 4, x, rect.bottom() - 4)
