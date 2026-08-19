import os
import unittest
from PySide6.QtWidgets import QApplication

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication.instance() or QApplication([])

from src.modules.fans_module import FanSettingsDialog, FansModule
from src.modules.base_module import ModuleStatus
from src.ui.style import COLOR_STATUS_CRITICAL, COLOR_STATUS_WARNING


class TestFansModule(unittest.TestCase):
    def setUp(self):
        self.module = FansModule()

    def test_fans_widget_creation(self):
        widget = self.module.get_widget()
        self.assertIsNotNone(widget)

    def test_fans_update(self):
        self.module.get_widget()
        self.module.update_data()
        self.assertEqual(self.module.status, ModuleStatus.NORMAL)

    def test_fans_custom_naming(self):
        self.module.custom_names["fan1"] = "Ventilador CPU Test"
        self.assertEqual(self.module.custom_names["fan1"], "Ventilador CPU Test")

    def test_fan_settings_accepts_rpm_values_and_saves_choices(self):
        dialog = FanSettingsDialog(None, {"cpu_fan": 1259}, {}, None, {}, {}, False, True)
        self.assertEqual(dialog.rows["cpu_fan"]["name"].text(), "cpu_fan")
        dialog.rows["cpu_fan"]["name"].setText("CPU")
        dialog.rows["cpu_fan"]["visible"].setChecked(True)
        dialog._save()
        self.assertEqual(dialog.custom_names["cpu_fan"], "CPU")
        self.assertEqual(dialog.visible_fans, ["cpu_fan"])

    def test_fans_render_individual_colored_chip(self):
        self.module.get_widget()
        self.module.visible_fans = ["cpu_fan"]
        self.module.custom_names = {"cpu_fan": "CPU"}
        self.module.fan_colors = {"cpu_fan": "#FF0055"}
        self.module._render_fans({"cpu_fan": 1259})
        self.assertEqual(self.module.fan_chips["cpu_fan"].label.text(), "CPU: 1259 RPM")

    def test_fan_chip_reserves_four_rpm_digits_without_shrinking(self):
        self.module.get_widget()
        self.module.visible_fans = ["cpu_fan"]
        self.module.custom_names = {"cpu_fan": "CPU"}
        self.module._render_fans({"cpu_fan": 12345})
        expanded_width = self.module._largest_required_width
        self.module._render_fans({"cpu_fan": 125})
        self.assertGreaterEqual(self.module._largest_required_width, expanded_width)
        reserved = self.module.fan_chips["cpu_fan"].label.minimumWidth()
        four_digits = self.module.fan_chips["cpu_fan"].label.fontMetrics().horizontalAdvance("CPU: 9999 RPM")
        self.assertGreaterEqual(reserved, four_digits)

    def test_slow_fan_keeps_its_identity_colour_but_uses_alert_colours(self):
        self.module.get_widget()
        self.module.visible_fans = ["cpu_fan"]
        self.module.custom_names = {"cpu_fan": "CPU"}
        self.module.fan_colors = {"cpu_fan": "#00F0FF"}
        self.module.fan_min_rpm = {"cpu_fan": 500}
        self.module._render_fans({"cpu_fan": 200})
        chip = self.module.fan_chips["cpu_fan"]
        self.assertIn(COLOR_STATUS_WARNING, chip.styleSheet())
        self.assertIn(COLOR_STATUS_CRITICAL.lower(), chip.label.styleSheet())

    def test_compact_mode_and_manual_order(self):
        self.module.get_widget()
        self.module.visible_fans = ["cpu_fan", "gpu_fan"]
        self.module.custom_names = {"cpu_fan": "CPU", "gpu_fan": "GPU"}
        self.module.compact_mode = True
        self.module._last_fans = {"cpu_fan": 1259, "gpu_fan": 1500}
        self.module._render_fans(self.module._last_fans)
        self.assertEqual(self.module.fan_chips["cpu_fan"].label.text(), "CPU 1259")
        self.module.reorder_fan("gpu_fan", 0)
        self.assertEqual(self.module.visible_fans, ["gpu_fan", "cpu_fan"])

    def tearDown(self):
        self.module.cleanup()


if __name__ == "__main__":
    unittest.main()
