import json
import os
from pathlib import Path
from typing import Any, Dict, List
from PySide6.QtCore import QObject, Signal

from src.core.logger import get_config_dir, get_logger


DEFAULT_CONFIG: Dict[str, Any] = {
    "version": "1.0.0",
    "monitor_index": 0,
    "height": 36,
    "min_height": 28,
    "max_height": 100,
    "transparency": 0.92,
    "is_locked": False,
    "autostart": False,
    "active_modules": [
        "cpu_module",
        "fans_module",
        "dummy_gpu",
        "dummy_ram",
        "dummy_net",
    ],
    "module_configs": {},
}


class ConfigManager(QObject):
    """Manages persistent application configuration with Qt signal notifications."""

    config_changed = Signal()
    lock_changed = Signal(bool)
    height_changed = Signal(int)
    transparency_changed = Signal(float)
    modules_changed = Signal(list)
    monitor_changed = Signal(int)

    def __init__(self, config_filename: str = "config.json"):
        super().__init__()
        self.logger = get_logger()
        self.config_dir = get_config_dir()
        self.config_path = self.config_dir / config_filename
        self._data: Dict[str, Any] = dict(DEFAULT_CONFIG)
        self.load_config()

    def load_config(self) -> None:
        """Loads configuration from JSON file or initializes defaults."""
        if not self.config_path.exists():
            self.logger.info("Config file not found. Creating defaults at %s", self.config_path)
            self._data = dict(DEFAULT_CONFIG)
            self.save_config()
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    # Merge with default config to ensure new keys exist
                    merged = dict(DEFAULT_CONFIG)
                    merged.update(loaded)
                    self._data = merged
                    self.logger.info("Config loaded successfully from %s", self.config_path)
                else:
                    self.logger.warning("Invalid config format in %s, resetting to default", self.config_path)
                    self._data = dict(DEFAULT_CONFIG)
                    self.save_config()
        except Exception as e:
            self.logger.error("Failed to read config file %s: %s", self.config_path, e)
            self._data = dict(DEFAULT_CONFIG)

    def save_config(self) -> bool:
        """Saves current configuration to JSON file atomically."""
        temp_path = self.config_path.with_suffix(".tmp")
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
            temp_path.replace(self.config_path)
            self.logger.debug("Config saved successfully to %s", self.config_path)
            return True
        except Exception as e:
            self.logger.error("Error writing config to %s: %s", self.config_path, e)
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
            return False

    def reset_defaults(self) -> None:
        """Resets all configuration values to defaults."""
        self._data = dict(DEFAULT_CONFIG)
        self.save_config()
        self.config_changed.emit()
        self.lock_changed.emit(self.is_locked)
        self.height_changed.emit(self.height)
        self.transparency_changed.emit(self.transparency)
        self.modules_changed.emit(self.active_modules)
        self.monitor_changed.emit(self.monitor_index)

    # --- Properties & Getters/Setters ---

    @property
    def monitor_index(self) -> int:
        return self._data.get("monitor_index", 0)

    @monitor_index.setter
    def monitor_index(self, val: int) -> None:
        if self._data.get("monitor_index") != val:
            self._data["monitor_index"] = max(0, val)
            self.save_config()
            self.monitor_changed.emit(self.monitor_index)
            self.config_changed.emit()

    @property
    def height(self) -> int:
        return self._data.get("height", 36)

    @height.setter
    def height(self, val: int) -> None:
        min_h = self.min_height
        max_h = self.max_height
        clamped = max(min_h, min(max_h, val))
        if self._data.get("height") != clamped:
            self._data["height"] = clamped
            self.save_config()
            self.height_changed.emit(clamped)
            self.config_changed.emit()

    @property
    def min_height(self) -> int:
        return self._data.get("min_height", 28)

    @property
    def max_height(self) -> int:
        return self._data.get("max_height", 100)

    @property
    def transparency(self) -> float:
        return self._data.get("transparency", 0.92)

    @transparency.setter
    def transparency(self, val: float) -> None:
        clamped = max(0.1, min(1.0, float(val)))
        if abs(self._data.get("transparency", 0.92) - clamped) > 0.001:
            self._data["transparency"] = clamped
            self.save_config()
            self.transparency_changed.emit(clamped)
            self.config_changed.emit()

    @property
    def is_locked(self) -> bool:
        return self._data.get("is_locked", False)

    @is_locked.setter
    def is_locked(self, val: bool) -> None:
        val_bool = bool(val)
        if self._data.get("is_locked") != val_bool:
            self._data["is_locked"] = val_bool
            self.save_config()
            self.lock_changed.emit(val_bool)
            self.config_changed.emit()

    @property
    def autostart(self) -> bool:
        return self._data.get("autostart", False)

    @autostart.setter
    def autostart(self, val: bool) -> None:
        val_bool = bool(val)
        if self._data.get("autostart") != val_bool:
            self._data["autostart"] = val_bool
            self.save_config()
            self.config_changed.emit()

    @property
    def active_modules(self) -> List[str]:
        return list(self._data.get("active_modules", []))

    @active_modules.setter
    def active_modules(self, modules: List[str]) -> None:
        if self._data.get("active_modules") != modules:
            self._data["active_modules"] = list(modules)
            self.save_config()
            self.modules_changed.emit(self.active_modules)
            self.config_changed.emit()

    def get_module_config(self, module_id: str) -> Dict[str, Any]:
        """Returns the custom configuration dict for a specific module."""
        return self._data.get("module_configs", {}).get(module_id, {})

    def set_module_config(self, module_id: str, cfg: Dict[str, Any]) -> None:
        """Updates the custom configuration dict for a specific module."""
        if "module_configs" not in self._data:
            self._data["module_configs"] = {}
        self._data["module_configs"][module_id] = cfg
        self.save_config()
        self.config_changed.emit()
