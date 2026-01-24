import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Mock tkinter before importing the module
mock_tk = MagicMock()
sys.modules['tkinter'] = mock_tk
sys.modules['tkinter.filedialog'] = MagicMock()
sys.modules['tkinter.messagebox'] = MagicMock()

# Mock ImageTk because it requires a running Tk instance usually
sys.modules['PIL.ImageTk'] = MagicMock()

# Add the directory to path so we can import the file
sys.path.append(os.path.join(os.getcwd(), 'Test codes'))

import OperationalCode

class TestSchlierenApp(unittest.TestCase):
    def setUp(self):
        self.root = MagicMock()

        # Canvas
        mock_canvas_instance = MagicMock()
        mock_canvas_instance.winfo_width.return_value = 100
        mock_canvas_instance.winfo_height.return_value = 100
        mock_tk.Canvas.return_value = mock_canvas_instance

        # Scale
        mock_scale_instance = MagicMock()
        mock_scale_instance.get.return_value = 5
        mock_tk.Scale.return_value = mock_scale_instance

        # Entry: use side_effect to return a NEW mock for each call
        def create_mock_entry(*args, **kwargs):
            m = MagicMock()
            m.get.return_value = "100" # Default
            return m
        mock_tk.Entry.side_effect = create_mock_entry

        # StringVar: ensure distinct instances
        def create_mock_stringvar(*args, **kwargs):
            return MagicMock()
        mock_tk.StringVar.side_effect = create_mock_stringvar

        self.app = OperationalCode.SchlierenApp(self.root)

        # Now we can customize them individually
        self.app.dpi_entry.get.return_value = "300"
        self.app.density_entry.get.return_value = "10"
        self.app.dot_size_scale.get.return_value = 5
        self.app.width_entry.get.return_value = "100"
        self.app.height_entry.get.return_value = "100"
        self.app.paper_width_entry.get.return_value = "1.0"
        self.app.paper_height_entry.get.return_value = "1.0"

    def test_initial_state(self):
        self.assertEqual(self.app.current_mode, 'random')

    def test_set_mode(self):
        self.app.set_mode('linear')
        self.assertEqual(self.app.current_mode, 'linear')
        self.app.linear_button.config.assert_called()

    def test_generate_pattern_random(self):
        """Test random pattern generation."""
        drawer = MagicMock()
        self.app.current_mode = 'random'
        _, img = self.app.generate_pattern(drawer, 100, 100, 300, 10, 5)
        # Check if draw_dot was called
        self.assertTrue(drawer.draw_dot.called)
        self.assertIsNone(img)

    def test_generate_pattern_linear(self):
        """Test linear pattern generation."""
        drawer = MagicMock()
        self.app.current_mode = 'linear'
        _, img = self.app.generate_pattern(drawer, 100, 100, 300, 10, 5)
        self.assertTrue(drawer.draw_dot.called)
        self.assertIsNone(img)

    def test_generate_pattern_static(self):
        """Test static pattern generation."""
        drawer = MagicMock()
        self.app.current_mode = 'static'
        _, img = self.app.generate_pattern(drawer, 100, 100, 300, 10, 5)
        self.assertIsNotNone(img)
        # We cannot check isinstance(img, Image.Image) easily if we mocked PIL,
        # but we didn't mock PIL.Image, only PIL.ImageTk.
        # pylint: disable=import-outside-toplevel
        from PIL import Image
        self.assertIsInstance(img, Image.Image)

    def test_count_dots(self):
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (100, 100), 'white')
        draw = ImageDraw.Draw(img)
        draw.rectangle((10, 10, 20, 20), fill='black')

        count = OperationalCode.count_dots(img)
        self.assertEqual(count, 1)

    def test_update_output_dimensions(self):
        self.app.dpi_entry.get.return_value = "100"
        self.app.paper_width_entry.get.return_value = "2.0"
        self.app.paper_height_entry.get.return_value = "3.0"

        self.app.update_output_dimensions()

        self.app.width_var.set.assert_called_with("200")
        self.app.height_var.set.assert_called_with("300")

    @patch('OperationalCode.CanvasDrawer')
    def test_update_preview(self, MockCanvasDrawer):
        self.app.update_preview()
        MockCanvasDrawer.assert_called()
        self.app.canvas.delete.assert_called_with('all')

    @patch('OperationalCode.ImageDrawer')
    @patch('OperationalCode.filedialog.asksaveasfilename')
    @patch('PIL.Image.new') # Mock creation of image to avoid actual memory usage
    def test_save_image(self, mock_image_new, mock_asksaveas, MockImageDrawer):
        mock_asksaveas.return_value = "/tmp/test.png"
        mock_img = MagicMock()
        mock_image_new.return_value = mock_img

        # Mock convert for count_dots
        mock_img.convert.return_value = MagicMock()
        # We need count_dots to work or we mock count_dots too

        with patch('OperationalCode.count_dots', return_value=10):
            self.app.save_image()

        mock_img.save.assert_called()

if __name__ == '__main__':
    unittest.main()
