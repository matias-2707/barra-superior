import os
import shutil
import tempfile
import unittest

from PySide6.QtWidgets import QApplication

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication.instance() or QApplication([])

from src.core.config import ConfigManager
from src.modules.base_module import ModuleStatus
from src.modules.dummy.dummy_cpu import DummyCpuModule
from src.modules.dummy.dummy_gpu import DummyGpuModule
from src.modules.module_registry import ModuleRegistry
from src.ui.layout_manager import ModuleLayoutManager


class TestModuleLayoutManagerLifecycle(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        os.environ["CINNAMON_BAR_CONFIG_DIR"] = self.test_dir
        self.config = ConfigManager("layout_test.json")
        self.registry = ModuleRegistry()
        for module_id in ("dummy_cpu", "dummy_gpu"):
            self.registry.remove_instance(module_id)
        self.registry.register(DummyCpuModule)
        self.registry.register(DummyGpuModule)

    def tearDown(self):
        if hasattr(self, "layout_manager"):
            self.layout_manager.deleteLater()
        for module_id in ("dummy_cpu", "dummy_gpu"):
            self.registry.remove_instance(module_id)
        app.processEvents()
        shutil.rmtree(self.test_dir, ignore_errors=True)
        os.environ.pop("CINNAMON_BAR_CONFIG_DIR", None)

    def test_removed_module_is_stopped_and_removed_from_registry(self):
        self.config.active_modules = ["dummy_cpu"]
        self.layout_manager = ModuleLayoutManager(self.config)
        module = self.registry.get_module_instance("dummy_cpu")
        self.assertTrue(module.timer.isActive())

        self.config.active_modules = []

        self.assertFalse(module.timer.isActive())
        self.assertNotIn("dummy_cpu", self.registry._instances)

    def test_reordered_module_keeps_a_valid_widget(self):
        self.config.active_modules = ["dummy_cpu", "dummy_gpu"]
        self.layout_manager = ModuleLayoutManager(self.config)
        cpu_module = self.registry.get_module_instance("dummy_cpu")

        self.config.active_modules = ["dummy_gpu", "dummy_cpu"]
        app.processEvents()
        cpu_module._safe_update_data()

        self.assertNotEqual(cpu_module.status, ModuleStatus.ERROR)


if __name__ == "__main__":
    unittest.main()
