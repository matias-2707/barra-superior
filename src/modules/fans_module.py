import glob
import os
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional

import psutil
from PySide6.QtCore import QMimeData, QPoint, Qt
from PySide6.QtGui import QColor, QDrag, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from src.modules.base_module import BaseModule, ModuleStatus
from src.modules.module_registry import ModuleRegistry
from src.ui.style import (
    COLOR_ACCENT_CYAN, COLOR_STATUS_CRITICAL, COLOR_STATUS_NORMAL,
    COLOR_STATUS_WARNING, COLOR_TEXT_MUTED, COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY, QSS_DIALOG,
)


class FanHistoryGraph(QWidget):
    """Small RPM history graph used in the optional hover popup."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.history = deque(maxlen=30)
        self.setFixedSize(210, 56)

    def set_history(self, history) -> None:
        self.history = deque(history, maxlen=30)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#161D2A"))
        painter.setPen(QPen(QColor("#26334A"), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        if len(self.history) < 2:
            return
        ceiling = max(1, max(self.history))
        path = QPainterPath()
        for index, value in enumerate(self.history):
            x = 2 + index * (self.width() - 4) / (len(self.history) - 1)
            y = self.height() - 3 - (value / ceiling) * (self.height() - 6)
            point = QPoint(round(x), round(y))
            path.moveTo(point) if index == 0 else path.lineTo(point)
        painter.setPen(QPen(QColor(COLOR_ACCENT_CYAN), 1.5))
        painter.drawPath(path)


class FanHistoryPopup(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.ToolTip | Qt.FramelessWindowHint)
        self.setStyleSheet(
            "QFrame { background: #0F141C; border: 1px solid #00F0FF; border-radius: 6px; }"
            "QLabel { color: #E2E8F0; font-size: 11px; }"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(9, 8, 9, 8)
        self.title = QLabel()
        self.title.setStyleSheet("font-weight: bold; color: #00F0FF;")
        self.graph = FanHistoryGraph(self)
        self.details = QLabel()
        layout.addWidget(self.title)
        layout.addWidget(self.graph)
        layout.addWidget(self.details)

    def set_data(self, fan_id: str, display_name: str, history, timestamp: str) -> None:
        values = list(history)
        self.title.setText(f"{display_name} · {fan_id}")
        self.graph.set_history(values)
        if values:
            self.details.setText(f"Actual: {values[-1]} RPM  |  Mín.: {min(values)}  |  Máx.: {max(values)}\nÚltima lectura: {timestamp}")


class FanChip(QFrame):
    """A draggable, colour-identified card for one fan."""

    def __init__(self, module, fan_id: str, parent=None):
        super().__init__(parent)
        self.module = module
        self.fan_id = fan_id
        self._drag_start: Optional[QPoint] = None
        self.popup = FanHistoryPopup()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        self.inner = QFrame(self)
        self.inner_layout = QHBoxLayout(self.inner)
        self.inner_layout.setContentsMargins(5, 1, 5, 1)
        self.label = QLabel(self.inner)
        self.label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.inner_layout.addWidget(self.label)
        layout.addWidget(self.inner)

    def set_data(self, display_name: str, rpm: int, color: QColor, status: str, tooltip: str) -> None:
        alert = status != "normal"
        border = {"normal": COLOR_STATUS_NORMAL, "slow": COLOR_STATUS_WARNING, "stopped": COLOR_STATUS_CRITICAL}[status]
        color = color if color.isValid() else QColor(COLOR_ACCENT_CYAN)
        tint = QColor(color)
        tint.setAlpha(35)
        self.setStyleSheet(f"QFrame {{ background: transparent; border: 2px solid {border}; border-radius: 6px; }}")
        self.inner.setStyleSheet(
            f"QFrame {{ background: rgba({tint.red()}, {tint.green()}, {tint.blue()}, {tint.alpha()}); "
            f"border: 1px solid {color.name()}; border-radius: 4px; }}"
        )
        text = f"{display_name} {rpm}" if self.module.compact_mode else f"{display_name}: {rpm} RPM"
        self.label.setText(text)
        text_color = QColor(COLOR_STATUS_CRITICAL).name() if alert else color.name()
        self.label.setStyleSheet(f"color: {text_color}; font-size: 11px; font-weight: 600; border: none; background: transparent;")
        reserve_rpm = max(9999, rpm)
        reserve = f"{display_name} {reserve_rpm}" if self.module.compact_mode else f"{display_name}: {reserve_rpm} RPM"
        self.label.setMinimumWidth(self.label.fontMetrics().horizontalAdvance(reserve) + 1)
        self.setMinimumWidth(self.label.minimumWidth() + 14)
        self.setToolTip(tooltip)

    def enterEvent(self, event) -> None:
        if self.module.show_history_on_hover:
            self.module.show_history_popup(self)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self.popup.hide()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and not self.module.is_locked():
            self._drag_start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.LeftButton and self._drag_start and not self.module.is_locked():
            if (event.position().toPoint() - self._drag_start).manhattanLength() >= 8:
                drag = QDrag(self)
                mime = QMimeData()
                mime.setText(f"cinnamon_bar_fan:{self.fan_id}")
                drag.setMimeData(mime)
                drag.setPixmap(self.grab())
                drag.exec(Qt.MoveAction)
                self._drag_start = None
                return
        super().mouseMoveEvent(event)


class FanChipsContainer(QWidget):
    """Drop target which persists the manual order of fan cards."""

    def __init__(self, module, parent=None):
        super().__init__(parent)
        self.module = module
        self.setAcceptDrops(True)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(4)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().text().startswith("cinnamon_bar_fan:") and not self.module.is_locked():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        self.dragEnterEvent(event)

    def dropEvent(self, event) -> None:
        text = event.mimeData().text()
        if not text.startswith("cinnamon_bar_fan:"):
            event.ignore()
            return
        index = 0
        for position in range(self.layout.count()):
            widget = self.layout.itemAt(position).widget()
            if widget and event.position().x() > widget.geometry().center().x():
                index = position + 1
        self.module.reorder_fan(text.split(":", 1)[1], index)
        event.acceptProposedAction()


class FanSettingsDialog(QDialog):
    """Configuration for each fan's label, visibility, threshold and colour."""

    def __init__(self, parent, detected_fans, custom_names, visible_fans, fan_colors, fan_min_rpm, compact_mode, show_history):
        super().__init__(parent)
        self.detected_fans, self.custom_names = detected_fans, dict(custom_names)
        self.visible_fans, self.fan_colors = visible_fans, dict(fan_colors)
        self.fan_min_rpm = dict(fan_min_rpm)
        self.rows = {}
        self.setWindowTitle("Configurar ventiladores")
        self.setMinimumWidth(680)
        self.setStyleSheet(QSS_DIALOG)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Configure cada ventilador. El borde exterior marca estado; el interior conserva su color."))
        self.compact = QCheckBox("Modo compacto (ej.: CPU 1259)")
        self.compact.setChecked(compact_mode)
        self.history = QCheckBox("Mostrar historial de RPM al pasar el cursor")
        self.history.setChecked(show_history)
        layout.addWidget(self.compact)
        layout.addWidget(self.history)
        grid = QGridLayout()
        for col, heading in enumerate(("Ver", "Sensor", "Nombre", "Mín. RPM", "Color")):
            grid.addWidget(QLabel(heading), 0, col)
        fan_ids = list(dict.fromkeys([*detected_fans, *custom_names, *(visible_fans or []), *fan_colors, *fan_min_rpm]))
        for row, fan_id in enumerate(fan_ids, 1):
            visible = QCheckBox()
            visible.setChecked(visible_fans is None or fan_id in visible_fans)
            name = QLineEdit(str(custom_names.get(fan_id, fan_id)))
            minimum = QSpinBox()
            minimum.setRange(0, 20000)
            minimum.setSuffix(" RPM")
            minimum.setValue(int(fan_min_rpm.get(fan_id, 500)))
            color = QPushButton()
            color.setFixedWidth(88)
            self._set_color(color, fan_colors.get(fan_id, COLOR_ACCENT_CYAN))
            color.clicked.connect(lambda _=False, key=fan_id, button=color: self._pick_color(key, button))
            grid.addWidget(visible, row, 0, alignment=Qt.AlignCenter)
            grid.addWidget(QLabel(fan_id), row, 1)
            grid.addWidget(name, row, 2)
            grid.addWidget(minimum, row, 3)
            grid.addWidget(color, row, 4)
            self.rows[fan_id] = {"visible": visible, "name": name, "minimum": minimum, "color": color}
        layout.addLayout(grid)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel, save = QPushButton("Cancelar"), QPushButton("Guardar")
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self._save)
        save.setDefault(True)
        buttons.addWidget(cancel); buttons.addWidget(save)
        layout.addLayout(buttons)

    def _set_color(self, button, color) -> None:
        chosen = QColor(color)
        if not chosen.isValid(): chosen = QColor(COLOR_ACCENT_CYAN)
        button.setProperty("fan_color", chosen.name())
        button.setText(chosen.name().upper())
        button.setStyleSheet(f"background: {chosen.name()}; color: {'#0F141C' if chosen.lightness() > 150 else '#E2E8F0'};")

    def _pick_color(self, fan_id, button) -> None:
        chosen = QColorDialog.getColor(QColor(button.property("fan_color")), self, f"Color de {fan_id}")
        if chosen.isValid(): self._set_color(button, chosen.name())

    def _save(self) -> None:
        self.visible_fans = []
        for fan_id, row in self.rows.items():
            self.custom_names[fan_id] = row["name"].text().strip() or fan_id
            self.fan_min_rpm[fan_id] = row["minimum"].value()
            self.fan_colors[fan_id] = row["color"].property("fan_color")
            if row["visible"].isChecked(): self.visible_fans.append(fan_id)
        self.compact_mode, self.show_history = self.compact.isChecked(), self.history.isChecked()
        self.accept()


class FansModule(BaseModule):
    module_id = "fans_module"
    name = "Ventiladores (Real)"
    description = "RPM, alertas, historial y tarjetas configurables por ventilador"
    version = "3.0.0"
    default_interval_ms, preferred_width = 1500, 200

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config=config)
        self.custom_names = self.config.get("fan_names", {})
        self.visible_fans = self.config.get("visible_fans")
        self.fan_colors = self.config.get("fan_colors", {})
        self.fan_min_rpm = self.config.get("fan_min_rpm", {})
        self.compact_mode = self.config.get("compact_mode", False)
        self.show_history_on_hover = self.config.get("show_history_on_hover", True)
        self.fan_chips, self.histories, self.last_seen = {}, {}, {}
        self._known_sensor_ids: Optional[set] = None
        self._last_fans: Dict[str, int] = {}
        self._largest_required_width = self.preferred_width

    def init_module(self) -> None:
        for key in ("fan_names", "visible_fans", "fan_colors", "fan_min_rpm", "compact_mode", "show_history_on_hover"):
            if key in self.config: setattr(self, {"fan_names":"custom_names"}.get(key, key), self.config[key])

    def is_locked(self) -> bool:
        # The parent layout controls bar locking; chips default to draggable when standalone.
        wrapper = self.card_container.parentWidget() if self.card_container else None
        return bool(wrapper and getattr(wrapper, "is_locked_fn", lambda: False)())

    def create_widget(self, parent=None):
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0); layout.setSpacing(5)
        title = QLabel("🌀 FAN:")
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)
        self.chips_container = FanChipsContainer(self, container)
        layout.addWidget(self.chips_container)
        return container

    def update_data(self) -> None:
        fans = self._read_system_fans()
        self._detect_sensor_changes(set(fans))
        self._last_fans = fans
        now = datetime.now().strftime("%H:%M:%S")
        for fan_id, rpm in fans.items():
            self.histories.setdefault(fan_id, deque(maxlen=30)).append(rpm)
            self.last_seen[fan_id] = now
        self._render_fans(fans)
        self.set_status(ModuleStatus.NORMAL)

    def _detect_sensor_changes(self, current_ids: set) -> None:
        if self._known_sensor_ids is not None:
            added, removed = current_ids - self._known_sensor_ids, self._known_sensor_ids - current_ids
            if added or removed:
                parts = ([f"detectados: {', '.join(sorted(added))}"] if added else []) + ([f"no disponibles: {', '.join(sorted(removed))}"] if removed else [])
                message = "Cambios en sensores FAN — " + "; ".join(parts)
                self.logger.warning(message)
                if self.widget: self.widget.setToolTip(message)
        self._known_sensor_ids = current_ids

    def _render_fans(self, fans: Dict[str, int]) -> None:
        while self.chips_container.layout.count():
            item = self.chips_container.layout.takeAt(0)
            old_chip = item.widget()
            if isinstance(old_chip, FanChip):
                old_chip.popup.close()
                old_chip.popup.deleteLater()
            if old_chip:
                old_chip.deleteLater()
        self.fan_chips = {}
        visible = list(fans) if self.visible_fans is None else self.visible_fans
        shown = [(fan_id, fans[fan_id]) for fan_id in visible if fan_id in fans]
        if not shown:
            empty = QLabel("Sin ventiladores seleccionados" if fans else "0 RPM")
            empty.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 11px;")
            self.chips_container.layout.addWidget(empty)
        for fan_id, rpm in shown:
            minimum = int(self.fan_min_rpm.get(fan_id, 500))
            state = "stopped" if rpm <= 0 else "slow" if rpm < minimum else "normal"
            history = self.histories.get(fan_id, [])
            tooltip = (f"Sensor: {fan_id}\nActual: {rpm} RPM\nUmbral: {minimum} RPM\n"
                       f"Mín./Máx. sesión: {min(history) if history else rpm} / {max(history) if history else rpm} RPM\n"
                       f"Última lectura: {self.last_seen.get(fan_id, '—')}")
            chip = FanChip(self, fan_id, self.chips_container)
            chip.set_data(self.custom_names.get(fan_id, fan_id), rpm, QColor(self.fan_colors.get(fan_id, COLOR_ACCENT_CYAN)), state, tooltip)
            self.chips_container.layout.addWidget(chip)
            self.fan_chips[fan_id] = chip
        self._grow_module_width()

    def _grow_module_width(self) -> None:
        if not self.card_container: return
        self.chips_container.layout.activate(); self.widget.layout().activate(); self.card_container.layout.activate()
        self._largest_required_width = max(self._largest_required_width, self.card_container.minimumSizeHint().width())
        wrapper = self.card_container.parentWidget()
        if wrapper and wrapper.width() < self._largest_required_width: wrapper.setFixedWidth(self._largest_required_width)

    def show_history_popup(self, chip: FanChip) -> None:
        history = self.histories.get(chip.fan_id, [])
        chip.popup.set_data(chip.fan_id, self.custom_names.get(chip.fan_id, chip.fan_id), history, self.last_seen.get(chip.fan_id, "—"))
        chip.popup.move(chip.mapToGlobal(QPoint(0, chip.height() + 4)))
        chip.popup.show(); chip.popup.raise_()

    def reorder_fan(self, fan_id: str, target_index: int) -> None:
        order = list(self.visible_fans) if self.visible_fans is not None else list(self._last_fans)
        if fan_id not in order: return
        order.remove(fan_id); order.insert(min(target_index, len(order)), fan_id)
        self.visible_fans = order; self.config["visible_fans"] = order
        self.persist_config(); self._render_fans(self._last_fans)

    def _read_system_fans(self) -> Dict[str, int]:
        fans: Dict[str, int] = {}
        try:
            for chip_name, entries in getattr(psutil, "sensors_fans", lambda: {})().items():
                for index, item in enumerate(entries):
                    rpm = getattr(item, "current", 0) or 0
                    fans[item.label or f"{chip_name}_fan{index + 1}"] = int(rpm)
        except Exception as exc: self.logger.debug("Error reading psutil sensors_fans: %s", exc)
        if not fans:
            for directory in glob.glob("/sys/class/hwmon/hwmon*"):
                for path in glob.glob(os.path.join(directory, "fan*_input")):
                    try:
                        rpm = int(open(path).read().strip())
                        label_path = path.replace("_input", "_label")
                        fan_id = open(label_path).read().strip() if os.path.exists(label_path) else os.path.basename(path).replace("_input", "")
                        fans[fan_id] = rpm
                    except (ValueError, OSError): continue
        return fans

    def populate_context_menu(self, menu) -> None:
        action = menu.addAction("⚙️ Configurar ventiladores...")
        action.triggered.connect(self.open_settings_dialog)

    def open_settings_dialog(self) -> None:
        dialog = FanSettingsDialog(self.widget, self._last_fans or self._read_system_fans() or {"fan1": 0}, self.custom_names, self.visible_fans, self.fan_colors, self.fan_min_rpm, self.compact_mode, self.show_history_on_hover)
        if dialog.exec():
            self.custom_names, self.visible_fans = dialog.custom_names, dialog.visible_fans
            self.fan_colors, self.fan_min_rpm = dialog.fan_colors, dialog.fan_min_rpm
            self.compact_mode, self.show_history_on_hover = dialog.compact_mode, dialog.show_history
            self.config.update({"fan_names": self.custom_names, "visible_fans": self.visible_fans, "fan_colors": self.fan_colors, "fan_min_rpm": self.fan_min_rpm, "compact_mode": self.compact_mode, "show_history_on_hover": self.show_history_on_hover})
            self.persist_config(); self._render_fans(self._last_fans)

    def cleanup(self) -> None:
        for chip in self.fan_chips.values(): chip.popup.close(); chip.popup.deleteLater()
        super().cleanup()


ModuleRegistry.register(FansModule)
