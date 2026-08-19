import os
import unittest
from PySide6.QtWidgets import QApplication

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication.instance() or QApplication([])

from src.modules.cpu_module import CpuModule, CpuSparklineWidget
from src.modules.base_module import ModuleStatus


class TestCpuModule(unittest.TestCase):
    def setUp(self):
        self.module = CpuModule()

    def test_cpu_widget_creation(self):
        widget = self.module.get_widget()
        self.assertIsNotNone(widget)

    def test_cpu_update(self):
        self.module.get_widget()
        self.module.update_data()
        self.assertIn(self.module.status, [ModuleStatus.NORMAL, ModuleStatus.WARNING, ModuleStatus.CRITICAL])
        self.assertGreaterEqual(len(self.module.sparkline.history), 1)

    def test_sparkline(self):
        sparkline = CpuSparklineWidget(max_samples=5)
        sparkline.add_sample(50.0)
        sparkline.add_sample(75.0)
        self.assertEqual(len(sparkline.history), 5)

    def test_configurable_full_height_sparkline(self):
        module = CpuModule(config={"sparkline_width": 88})
        module.get_widget()
        self.assertEqual(module.sparkline.width(), 88)
        self.assertGreaterEqual(module.sparkline.minimumHeight(), 18)
        self.assertEqual(module.get_preferred_width(), 311)
        module.cleanup()

    def tearDown(self):
        self.module.cleanup()


if __name__ == "__main__":
    unittest.main()
