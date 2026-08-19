from collections import deque
from typing import Dict, List, Optional
import psutil

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QProgressBar,
    QPushButton,
    QSlider,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.modules.base_module import BaseModule, ModuleStatus
from src.modules.module_registry import ModuleRegistry
from src.ui.style import (
    COLOR_ACCENT_CYAN,
    COLOR_ACCENT_PURPLE,
    COLOR_BG_CARD,
    COLOR_BG_DARK,
    COLOR_BORDER,
    COLOR_STATUS_CRITICAL,
    COLOR_STATUS_WARNING,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    QSS_DIALOG,
)


class CpuSparklineWidget(QWidget):
    """CPU history graph that fills the available height of its module card."""

    def __init__(self, max_samples: int = 20, width: int = 52, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.max_samples = max_samples
        self.history = deque([0.0] * max_samples, maxlen=max_samples)
        self.set_graph_width(width)
        self.setMinimumHeight(18)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

    def set_graph_width(self, width: int) -> None:
        """Sets the graph width while leaving its height to the module layout."""
        self.setFixedWidth(max(24, min(120, int(width))))

    def sizeHint(self) -> QSize:
        return QSize(self.width(), 26)

    def minimumSizeHint(self) -> QSize:
        return QSize(self.width(), 18)

    def add_sample(self, val: float) -> None:
        self.history.append(val)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # Background frame
        painter.fillRect(0, 0, w, h, QColor("#161D2A"))
        painter.setPen(QPen(QColor("#26334A"), 1))
        painter.drawRect(0, 0, w - 1, h - 1)

        if not self.history:
            return

        # Calculate path points
        step_x = (w - 2) / float(self.max_samples - 1)
        path = QPainterPath()

        pts = []
        for i, val in enumerate(self.history):
            x = 1 + i * step_x
            y = (h - 2) - ((val / 100.0) * (h - 3))
            pts.append(QPoint(int(x), int(y)))

        if pts:
            path.moveTo(pts[0])
            for pt in pts[1:]:
                path.lineTo(pt)

            # Draw sparkline stroke
            painter.setPen(QPen(QColor(COLOR_ACCENT_CYAN), 1.5))
            painter.drawPath(path)

            # Draw filled area underneath line
            fill_path = QPainterPath(path)
            fill_path.lineTo(w - 1, h - 1)
            fill_path.lineTo(1, h - 1)
            fill_path.closeSubpath()

            fill_color = QColor(COLOR_ACCENT_CYAN)
            fill_color.setAlpha(40)
            painter.fillPath(fill_path, fill_color)


class CpuPerCorePopup(QFrame):
    """Popup window displaying detailed per-core CPU usage and frequency breakdown below top bar."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent, Qt.ToolTip | Qt.FramelessWindowHint)
        self.setObjectName("CpuPerCorePopup")
        self.setStyleSheet(
            f"QFrame#CpuPerCorePopup {{ background-color: {COLOR_BG_DARK}; border: 1px solid {COLOR_ACCENT_CYAN}; border-radius: 8px; }}"
            f"QLabel {{ color: {COLOR_TEXT_PRIMARY}; font-size: 11px; }}"
        )

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(12, 10, 12, 10)
        self.main_layout.setSpacing(6)

        title = QLabel("🖥️ Desglose por Núcleos de CPU")
        title.setStyleSheet(f"font-weight: bold; color: {COLOR_ACCENT_CYAN}; font-size: 12px;")
        self.main_layout.addWidget(title)

        self.grid = QGridLayout()
        self.grid.setSpacing(6)
        self.main_layout.addLayout(self.grid)

        self.core_widgets: List[Dict[str, QWidget]] = []

    def update_cores(self, cpu_percents: List[float], cpu_freqs: List[float]) -> None:
        num_cores = len(cpu_percents)

        # Re-build grid if core count changed
        if len(self.core_widgets) != num_cores:
            # Clear layout
            while self.grid.count() > 0:
                item = self.grid.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            self.core_widgets.clear()

            # Create rows (2 columns of cores)
            for i in range(num_cores):
                col_offset = (i % 2) * 3
                row = i // 2

                lbl_name = QLabel(f"Núcleo {i}:")
                lbl_name.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: 500;")

                lbl_val = QLabel("0%")
                lbl_val.setFixedWidth(36)

                bar = QProgressBar()
                bar.setRange(0, 100)
                bar.setFixedSize(60, 8)
                bar.setTextVisible(False)
                bar.setStyleSheet(
                    f"QProgressBar {{ background: #1E293B; border-radius: 4px; border: none; }}"
                    f"QProgressBar::chunk {{ background: {COLOR_ACCENT_CYAN}; border-radius: 4px; }}"
                )

                self.grid.addWidget(lbl_name, row, col_offset)
                self.grid.addWidget(lbl_val, row, col_offset + 1)
                self.grid.addWidget(bar, row, col_offset + 2)

                self.core_widgets.append({"label": lbl_val, "bar": bar})

            self.adjustSize()

        # Update core values
        for i, pct in enumerate(cpu_percents):
            if i < len(self.core_widgets):
                freq_str = ""
                if i < len(cpu_freqs):
                    freq_ghz = cpu_freqs[i] / 1000.0
                    freq_str = f" ({freq_ghz:.1f}GHz)"

                self.core_widgets[i]["label"].setText(f"{pct:.0f}%")
                self.core_widgets[i]["bar"].setValue(int(pct))


class CpuModuleSettingsDialog(QDialog):
    """Configuration modal dialog for CPU Module options."""

    def __init__(self, parent: QWidget, module_config: dict):
        super().__init__(parent)
        self.module_config = module_config
        self.setWindowTitle("Configuración de Módulo CPU")
        self.setFixedWidth(360)
        self.setStyleSheet(QSS_DIALOG)

        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(10)

        # 1. Popup Dropdown Hover Checkbox
        self.cb_popup = QCheckBox("Mostrar ventana desplegable al pasar el cursor")
        self.cb_popup.setChecked(self.module_config.get("enable_hover_popup", True))
        form.addRow("", self.cb_popup)

        # 2. Update Interval Slider
        interval_box = QHBoxLayout()
        self.slider_interval = QSlider(Qt.Horizontal)
        self.slider_interval.setRange(200, 3000)
        self.slider_interval.setSingleStep(100)
        curr_int = self.module_config.get("interval_ms", 1000)
        self.slider_interval.setValue(curr_int)

        self.lbl_interval = QLabel(f"{curr_int} ms")
        self.lbl_interval.setFixedWidth(50)
        self.slider_interval.valueChanged.connect(
            lambda v: self.lbl_interval.setText(f"{v} ms")
        )

        interval_box.addWidget(self.slider_interval)
        interval_box.addWidget(self.lbl_interval)
        form.addRow("Intervalo de actualización:", interval_box)

        # 3. Graph width: its height always follows the module card.
        graph_box = QHBoxLayout()
        self.slider_graph_width = QSlider(Qt.Horizontal)
        self.slider_graph_width.setRange(24, 120)
        self.slider_graph_width.setSingleStep(4)
        curr_graph_width = self.module_config.get("sparkline_width", 52)
        self.slider_graph_width.setValue(curr_graph_width)

        self.lbl_graph_width = QLabel(f"{curr_graph_width} px")
        self.lbl_graph_width.setFixedWidth(48)
        self.slider_graph_width.valueChanged.connect(
            lambda v: self.lbl_graph_width.setText(f"{v} px")
        )

        graph_box.addWidget(self.slider_graph_width)
        graph_box.addWidget(self.lbl_graph_width)
        form.addRow("Ancho de gráfica:", graph_box)

        layout.addLayout(form)

        # Buttons
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Guardar")
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save)

        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)

    def _save(self) -> None:
        self.module_config["enable_hover_popup"] = self.cb_popup.isChecked()
        self.module_config["interval_ms"] = self.slider_interval.value()
        self.module_config["sparkline_width"] = self.slider_graph_width.value()
        self.accept()


class CpuModule(BaseModule):
    """Real CPU monitoring module with per-core hover breakdown and inline sparkline."""

    module_id = "cpu_module"
    name = "CPU Monitor (Real)"
    description = "Uso de CPU, frecuencia GHz, temperatura y desglose por núcleos en ventana desplegable"
    version = "2.0.0"
    default_interval_ms = 1000
    # Leaves a small margin above Qt's calculated minimum so labels and graph never compress.
    preferred_width = 275
    default_sparkline_width = 52

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config=config)
        self.enable_hover_popup = self.config.get("enable_hover_popup", True)
        self.popup_window: Optional[CpuPerCorePopup] = None

    def init_module(self) -> None:
        self.enable_hover_popup = self.config.get("enable_hover_popup", True)

    def get_preferred_width(self) -> int:
        """Keeps labels separate and grows with a user-selected graph width."""
        if "width" in self.config:
            return self.config["width"]
        graph_width = max(24, min(120, int(self.config.get("sparkline_width", self.default_sparkline_width))))
        return self.preferred_width + graph_width - self.default_sparkline_width

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        container.setMouseTracking(True)
        container.installEventFilter(self)

        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("CPU:")
        title.setFixedWidth(28)
        title.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        # Main text label for usage % and freq
        self.lbl_main = QLabel("0% 0.0GHz")
        self.lbl_main.setFixedWidth(76)
        self.lbl_main.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.lbl_main)

        # Temperature label
        self.lbl_temp = QLabel("--°C")
        self.lbl_temp.setFixedWidth(40)
        self.lbl_temp.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 11px;")
        layout.addWidget(self.lbl_temp)

        # Inline sparkline graph
        self.sparkline = CpuSparklineWidget(
            max_samples=20,
            width=self.config.get("sparkline_width", self.default_sparkline_width),
            parent=container,
        )
        layout.addWidget(self.sparkline)

        # Create Core Breakdown Popup Window
        self.popup_window = CpuPerCorePopup()

        return container

    def update_data(self) -> None:
        # 1. Overall CPU usage %
        total_pct = psutil.cpu_percent(interval=None)

        # 2. CPU Frequencies
        freq_info = psutil.cpu_freq()
        current_ghz = (freq_info.current / 1000.0) if freq_info else 0.0

        # 3. CPU Temperature
        temp_val: Optional[float] = self._read_cpu_temperature()

        # Update Main Text
        self.lbl_main.setText(f"{total_pct:.0f}% {current_ghz:.1f}GHz")
        if temp_val is not None:
            self.lbl_temp.setText(f"{temp_val:.0f}°C")
        else:
            self.lbl_temp.setText("--°C")

        # Update Sparkline
        self.sparkline.add_sample(total_pct)

        # Update Per-Core Popup Data
        if self.enable_hover_popup and self.popup_window:
            per_cpu = psutil.cpu_percent(percpu=True)
            per_freq_objs = psutil.cpu_freq(percpu=True) or []
            per_freqs = [f.current for f in per_freq_objs]
            self.popup_window.update_cores(per_cpu, per_freqs)

        # Threshold Status Evaluation
        if temp_val and temp_val >= 85:
            self.set_status(ModuleStatus.CRITICAL)
        elif total_pct >= 90:
            self.set_status(ModuleStatus.CRITICAL)
        elif total_pct >= 75 or (temp_val and temp_val >= 75):
            self.set_status(ModuleStatus.WARNING)
        else:
            self.set_status(ModuleStatus.NORMAL)

    def _read_cpu_temperature(self) -> Optional[float]:
        """Attempts reading CPU temperature via psutil sensors_temperatures."""
        try:
            temps_dict = getattr(psutil, "sensors_temperatures", lambda: {})()
            for key in ["k10temp", "coretemp", "cpu_thermal", "nct6776", "zenpower"]:
                if key in temps_dict and temps_dict[key]:
                    for item in temps_dict[key]:
                        if hasattr(item, "current") and item.current > 0:
                            return float(item.current)
            # Fallback to first available positive temperature sensor
            for key, items in temps_dict.items():
                for item in items:
                    if hasattr(item, "current") and item.current > 0:
                        return float(item.current)
        except Exception as e:
            self.logger.debug("Error reading CPU temperature: %s", e)
        return None

    def eventFilter(self, watched, event: QEvent) -> bool:
        """Handles mouse hover enter/leave events to display per-core dropdown popup below bar."""
        if watched == self.widget:
            if event.type() == QEvent.Enter and self.enable_hover_popup and self.popup_window:
                self._show_popup()
            elif event.type() == QEvent.Leave and self.popup_window:
                self.popup_window.hide()

        return super().eventFilter(watched, event)

    def _show_popup(self) -> None:
        """Positions and shows the per-core breakdown popup window directly below module widget."""
        if not self.widget or not self.popup_window:
            return

        global_pos = self.widget.mapToGlobal(QPoint(0, self.widget.height()))
        popup_width = self.popup_window.width()
        popup_x = global_pos.x()
        popup_y = global_pos.y() + 4

        self.popup_window.move(popup_x, popup_y)
        self.popup_window.show()
        self.popup_window.raise_()

    def populate_context_menu(self, menu) -> None:
        """Adds custom CPU settings action to right-click menu."""
        act_cfg = menu.addAction("⚙️ Configuración CPU...")
        act_cfg.triggered.connect(self.open_settings_dialog)

    def open_settings_dialog(self) -> None:
        """Opens CPU module configuration modal dialog."""
        dlg = CpuModuleSettingsDialog(self.widget, self.config)
        if dlg.exec():
            self.enable_hover_popup = self.config.get("enable_hover_popup", True)
            self.update_interval_ms = self.config.get("interval_ms", self.default_interval_ms)
            if self.timer.isActive():
                self.timer.setInterval(self.update_interval_ms)
            if self.sparkline:
                self.sparkline.set_graph_width(
                    self.config.get("sparkline_width", self.default_sparkline_width)
                )
            # The wrapper width is fixed by the layout manager, so update it too.
            if self.card_container and self.card_container.parentWidget():
                self.card_container.parentWidget().setFixedWidth(self.get_preferred_width())
            self.persist_config()

    def cleanup(self) -> None:
        if self.popup_window:
            self.popup_window.close()
            self.popup_window.deleteLater()
            self.popup_window = None
        super().cleanup()
