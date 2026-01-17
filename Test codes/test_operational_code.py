import unittest
from unittest.mock import MagicMock, patch
import sys

# Mock tkinter before importing the module
mock_tk = MagicMock()
sys.modules['tkinter'] = mock_tk
sys.modules['tkinter.filedialog'] = MagicMock()
sys.modules['tkinter.messagebox'] = MagicMock()

# Fake StringVar to behave like the real one
class FakeStringVar:
    def __init__(self, value=""):
        self._value = value
    def get(self):
        return self._value
    def set(self, value):
        self._value = value

mock_tk.StringVar = FakeStringVar
# Remove explicit assignment of Scale, let it be a Mock
# mock_tk.Scale = MagicMock

# Import the module to be tested
sys.path.append("Test codes")
import OperationalCode

class TestSchlierenApp(unittest.TestCase):
    def setUp(self):
        self.root = MagicMock()

        # Configure the mock Scale
        # mock_tk.Scale is the class/constructor called in the code.
        # Its return_value is the instance created.
        scale_instance = mock_tk.Scale.return_value
        scale_instance.get.return_value = 5

        self.app = OperationalCode.SchlierenApp(self.root)

        # Mock canvas dimensions
        self.app.canvas.winfo_width.return_value = 960
        self.app.canvas.winfo_height.return_value = 540

    def test_initialization(self):
        self.assertEqual(self.app.current_mode, 'random')
        self.assertEqual(self.app.width_var.get(), str(OperationalCode.OUTPUT_WIDTH))

    def test_set_mode(self):
        self.app.set_mode('linear')
        self.assertEqual(self.app.current_mode, 'linear')

    @patch('OperationalCode.CanvasDrawer')
    def test_update_preview(self, mock_drawer_cls):
        mock_drawer = mock_drawer_cls.return_value

        self.app.update_preview()

        mock_drawer_cls.assert_called_with(self.app.canvas)
        mock_drawer.clear.assert_called_once()

    def test_get_parameters(self):
        # Set values using our FakeStringVar
        self.app.density_var.set("20")
        self.app.dpi_var.set("300")
        # Scale is a MagicMock instance
        self.app.dot_size_scale.get.return_value = 5

        density, dpi, dot_size = self.app.get_parameters()
        self.assertEqual(density, 20.0)
        self.assertEqual(dpi, 300)
        self.assertEqual(dot_size, 5)

    @patch('OperationalCode.filedialog.asksaveasfilename')
    @patch('OperationalCode.ImageDrawer')
    @patch('OperationalCode.Image')
    def test_save_image(self, mock_image, mock_drawer_cls, mock_asksave):
        mock_asksave.return_value = "/tmp/test.png"
        mock_image.new.return_value = MagicMock()

        # Mock count_dots
        self.app.count_dots = MagicMock(return_value=100)

        self.app.save_image()

        mock_asksave.assert_called_once()
        mock_image.new.assert_called()

    def test_generate_pattern_random(self):
        drawer = MagicMock()
        self.app.current_mode = 'random'
        self.app.generate_pattern(drawer, 100, 100, 5, 10, 100)
        self.assertTrue(drawer.draw_oval.called)

    def test_generate_pattern_linear(self):
        drawer = MagicMock()
        self.app.current_mode = 'linear'
        self.app.generate_pattern(drawer, 100, 100, 5, 10, 100)
        self.assertTrue(drawer.draw_oval.called)

if __name__ == '__main__':
    unittest.main()
