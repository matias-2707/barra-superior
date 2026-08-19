from typing import Dict, List, Optional, Type
from PySide6.QtCore import QObject, Signal

from src.core.logger import get_logger
from src.modules.base_module import BaseModule


class ModuleRegistry(QObject):
    """Singleton registry tracking available and active module classes and instances."""

    registry_updated = Signal()
    _instance: Optional["ModuleRegistry"] = None

    def __new__(cls) -> "ModuleRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        super().__init__()
        self._classes: Dict[str, Type[BaseModule]] = {}
        self._instances: Dict[str, BaseModule] = {}
        self.logger = get_logger()
        self._initialized = True

    @classmethod
    def register(cls, module_class: Type[BaseModule]) -> None:
        """Registers a module class into the system registry."""
        inst = cls()
        mod_id = module_class.module_id
        inst._classes[mod_id] = module_class
        inst.logger.info("Registered module class: %s (%s)", module_class.name, mod_id)
        inst.registry_updated.emit()

    def get_available_module_ids(self) -> List[str]:
        """Returns list of all registered module IDs."""
        return list(self._classes.keys())

    def get_module_class(self, module_id: str) -> Optional[Type[BaseModule]]:
        """Returns the module class for a given ID."""
        return self._classes.get(module_id)

    def get_module_instance(
        self, module_id: str, config: Optional[dict] = None
    ) -> Optional[BaseModule]:
        """Gets existing module instance or instantiates a new one."""
        if module_id in self._instances:
            return self._instances[module_id]

        cls_obj = self.get_module_class(module_id)
        if not cls_obj:
            self.logger.warning("Module ID '%s' not registered", module_id)
            return None

        try:
            instance = cls_obj(config=config)
            instance.init_module()
            self._instances[module_id] = instance
            self.logger.info("Instantiated module: %s (%s)", instance.name, module_id)
            return instance
        except Exception as e:
            self.logger.error("Failed to instantiate module '%s': %s", module_id, e, exc_info=True)
            return None

    def remove_instance(self, module_id: str) -> None:
        """Cleans up and removes an active module instance."""
        if module_id in self._instances:
            instance = self._instances.pop(module_id)
            try:
                instance.cleanup()
            except Exception as e:
                self.logger.error("Error cleaning up module '%s': %s", module_id, e)
