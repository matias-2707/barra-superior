import os
import shutil
import tempfile
import unittest
from pathlib import Path
from PySide6.QtWidgets import QApplication

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication.instance() or QApplication([])

from src.core.config import ConfigManager, DEFAULT_CONFIG


class TestConfigManager(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        os.environ["CINNAMON_BAR_CONFIG_DIR"] = self.test_dir
        self.config = ConfigManager(config_filename="test_config.json")

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)
        os.environ.pop("CINNAMON_BAR_CONFIG_DIR", None)

    def test_default_values(self):
        self.assertEqual(self.config.height, DEFAULT_CONFIG["height"])
        self.assertEqual(self.config.transparency, DEFAULT_CONFIG["transparency"])
        self.assertFalse(self.config.is_locked)

    def test_height_clamping(self):
        self.config.height = 10  # Below min (28)
        self.assertEqual(self.config.height, 28)
        self.config.height = 200  # Above max (100)
        self.assertEqual(self.config.height, 100)
        self.config.height = 48
        self.assertEqual(self.config.height, 48)

    def test_lock_toggle(self):
        signal_received = []

        def on_lock_changed(val):
            signal_received.append(val)

        self.config.lock_changed.connect(on_lock_changed)
        self.config.is_locked = True

        self.assertTrue(self.config.is_locked)
        self.assertEqual(signal_received, [True])

    def test_persistence_reload(self):
        self.config.height = 52
        self.config.transparency = 0.75
        self.config.is_locked = True
        self.config.active_modules = ["dummy_cpu", "dummy_ram"]

        # Instantiate second ConfigManager pointing to same file
        reloaded = ConfigManager(config_filename="test_config.json")
        self.assertEqual(reloaded.height, 52)
        self.assertAlmostEqual(reloaded.transparency, 0.75)
        self.assertTrue(reloaded.is_locked)
        self.assertEqual(reloaded.active_modules, ["dummy_cpu", "dummy_ram"])


if __name__ == "__main__":
    unittest.main()
