import os
import unittest
from PySide6.QtWidgets import QApplication

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication.instance() or QApplication([])

from src.modules.base_module import BaseModule, ModuleStatus
from src.modules.dummy.dummy_cpu import DummyCpuModule
from src.modules.dummy.dummy_failing import DummyFailingModule
from src.modules.module_registry import ModuleRegistry


class TestModuleSystem(unittest.TestCase):
    def setUp(self):
        self.registry = ModuleRegistry()
        self.registry.register(DummyCpuModule)
        self.registry.register(DummyFailingModule)

    def test_registry_registration(self):
        available = self.registry.get_available_module_ids()
        self.assertIn("dummy_cpu", available)
        self.assertIn("dummy_failing", available)

    def test_cpu_module_widget_and_update(self):
        mod = self.registry.get_module_instance("dummy_cpu")
        self.assertIsNotNone(mod)
        widget = mod.get_widget()
        self.assertIsNotNone(widget)

        # Trigger update
        mod.update_data()
        self.assertIn(mod.status, [ModuleStatus.NORMAL, ModuleStatus.WARNING, ModuleStatus.CRITICAL])

    def test_error_isolation_boundary(self):
        mod = DummyFailingModule()
        mod.get_widget()

        # Exception during update_data should be caught by _safe_update_data()
        mod._safe_update_data()

        # If it failed, status must be ERROR, and bar did NOT crash
        if mod.status == ModuleStatus.ERROR:
            self.assertIsNotNone(mod.last_error)
            self.assertIn("Simulated", mod.last_error)


if __name__ == "__main__":
    unittest.main()
