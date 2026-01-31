import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add directory to path
sys.path.append(os.path.join(os.getcwd(), 'Test codes'))

# Mock tkinter before importing the module
mock_tk = MagicMock()
sys.modules['tkinter'] = mock_tk
sys.modules['tkinter.filedialog'] = MagicMock()
sys.modules['tkinter.messagebox'] = MagicMock()

# Setup StringVar mock to behave somewhat realistically
def string_var_side_effect(*args, **kwargs):
    value = kwargs.get('value', '')
    m = MagicMock()
    val = [str(value)]

    def get():
        return val[0]
    def set(v):
        val[0] = str(v)

    m.get.side_effect = get
    m.set.side_effect = set
    return m

mock_tk.StringVar.side_effect = string_var_side_effect

# Setup Scale mock
mock_scale_instance = MagicMock()
mock_scale_instance.get.return_value = 5
mock_tk.Scale.return_value = mock_scale_instance

import OperationalCode

class TestSchlierenApp(unittest.TestCase):
    def setUp(self):
        self.root = MagicMock()

        # Configure Canvas mock return values BEFORE instantiation
        canvas_instance = MagicMock()
        canvas_instance.winfo_width.return_value = 960
        canvas_instance.winfo_height.return_value = 540
        mock_tk.Canvas.return_value = canvas_instance

        self.app = OperationalCode.SchlierenApp(self.root)

    def test_initialization(self):
        """Test that the app initializes with correct default values."""
        self.assertEqual(self.app.dpi_var.get(), "300")
        self.assertEqual(self.app.density_var.get(), "10")
        self.assertEqual(self.app.current_mode, 'random')

    def test_update_output_dimensions(self):
        """Test dimension calculations."""
        # 6.4 * 300 = 1920
        self.app.paper_width_var.set("6.4")
        self.app.paper_height_var.set("3.6")
        self.app.dpi_var.set("300")
        self.app.update_output_dimensions()

        self.assertEqual(self.app.width_var.get(), "1920")
        self.assertEqual(self.app.height_var.get(), "1080")

    @patch('OperationalCode.CanvasDrawer')
    def test_generate_pattern_calls(self, MockCanvasDrawer):
        """Test that generate_pattern calls drawing methods."""
        # Setup drawer mock
        drawer_instance = MockCanvasDrawer.return_value

        # Test Random Dots
        self.app.set_mode('random')
        # update_preview calls _generate_pattern
        self.app.update_preview()

        # Check if drawer.draw_oval was called
        self.assertTrue(drawer_instance.draw_oval.called)

        # Test Linear Dots
        drawer_instance.reset_mock()
        self.app.set_mode('linear')
        self.app.update_preview()
        self.assertTrue(drawer_instance.draw_oval.called)

        # Test Linear Squares
        drawer_instance.reset_mock()
        self.app.set_mode('linear-square')
        self.app.update_preview()
        self.assertTrue(drawer_instance.draw_rectangle.called)

    @patch('OperationalCode.Image')
    @patch('OperationalCode.ImageTk') # Mock ImageTk to avoid error in static mode
    def test_static_pattern(self, MockImageTk, MockImage):
        """Test static pattern generation."""
        # Mock Image.fromarray to return a mock image
        mock_img = MagicMock()
        MockImage.fromarray.return_value.convert.return_value = mock_img

        self.app.set_mode('static')

        # Should create an image from array
        self.assertTrue(MockImage.fromarray.called)
        # Should call canvas.create_image
        self.assertTrue(self.app.canvas.create_image.called)

    def test_get_settings_error_handling(self):
        """Test that get_settings handles invalid input."""
        self.app.density_var.set("invalid")
        size, density, dpi = self.app.get_settings()
        # Should return defaults
        self.assertEqual(size, 5) # Default max dot size
        self.assertEqual(density, 10) # Default density
        self.assertEqual(dpi, 300) # Default dpi

    @patch('OperationalCode.filedialog.asksaveasfilename')
    @patch('OperationalCode.messagebox.showinfo')
    def test_save_image(self, mock_showinfo, mock_asksaveas):
        """Test save_image functionality."""
        mock_asksaveas.return_value = "test_output.png"

        # Ensure valid settings
        self.app.width_var.set("100")
        self.app.height_var.set("100")
        self.app.paper_width_var.set("1")
        self.app.paper_height_var.set("1")
        self.app.dpi_var.set("100")
        self.app.density_var.set("10")

        with patch('OperationalCode.Image.new') as mock_image_new:
             mock_img = MagicMock()
             mock_image_new.return_value = mock_img

             self.app.save_image()

             # Check if save was called
             self.assertTrue(mock_img.save.called)
             self.assertTrue(mock_showinfo.called)

if __name__ == '__main__':
    unittest.main()
