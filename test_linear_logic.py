import unittest
import math
from imagebackground import calculate_linear_spacing

class TestLinearPattern(unittest.TestCase):
    def test_linear_spacing(self):
        # Case 1: 100 dots per sq inch, 300 DPI
        # linear_dpi = sqrt(100) = 10
        # spacing_px = 300 / 10 = 30
        self.assertEqual(calculate_linear_spacing(100, 300), 30)

    def test_linear_spacing_low_density(self):
        # Case 2: 1 dot per sq inch, 300 DPI
        # linear_dpi = 1
        # spacing_px = 300
        self.assertEqual(calculate_linear_spacing(1, 300), 300)

    def test_linear_spacing_fraction(self):
        # Case 3: 50 dots per sq inch, 300 DPI
        # linear_dpi = sqrt(50) ~= 7.071
        # spacing_px = 300 / 7.071 ~= 42.42 -> 42
        self.assertEqual(calculate_linear_spacing(50, 300), 42)

    def test_zero_density(self):
        # Case 4: 0 density, should default to 1 for linear_dpi?
        # Code says: linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        # linear_dpi = 1
        # spacing_px = 300 / 1 = 300
        self.assertEqual(calculate_linear_spacing(0, 300), 300)

    def test_high_density(self):
        # Case 5: 10000 dots per sq inch (100x100), 300 DPI
        # linear_dpi = 100
        # spacing_px = 3
        self.assertEqual(calculate_linear_spacing(10000, 300), 3)

if __name__ == '__main__':
    unittest.main()
