import unittest
from src.core.x11_strut import calculate_top_strut


class TestX11Strut(unittest.TestCase):
    def test_single_monitor_strut_calculation(self):
        # 1920x1080 monitor at origin (0, 0), bar height 36px
        strut_partial, strut_legacy = calculate_top_strut(
            bar_height=36,
            screen_x=0,
            screen_y=0,
            screen_width=1920,
            screen_height=1080,
        )

        # Expected top reservation = 36
        # Expected top_start_x = 0, top_end_x = 1919
        self.assertEqual(strut_partial[2], 36)      # top
        self.assertEqual(strut_partial[8], 0)       # top_start_x
        self.assertEqual(strut_partial[9], 1919)    # top_end_x
        self.assertEqual(strut_legacy[2], 36)       # top legacy

    def test_offset_monitor_strut_calculation(self):
        # Dual monitor setup: second monitor at x=1920, y=0, width=1920, height=1080
        strut_partial, strut_legacy = calculate_top_strut(
            bar_height=40,
            screen_x=1920,
            screen_y=0,
            screen_width=1920,
            screen_height=1080,
        )

        self.assertEqual(strut_partial[2], 40)
        self.assertEqual(strut_partial[8], 1920)
        self.assertEqual(strut_partial[9], 3839)    # 1920 + 1920 - 1


if __name__ == "__main__":
    unittest.main()
