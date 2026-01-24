"""
Schlieren Background Generator Application.

This module provides a GUI application to generate various dot patterns
used for Schlieren imaging backgrounds.
"""
import math
import os
import random
import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageTk

# Constants
INITIAL_MAX_DOT_SIZE = 5
INITIAL_DENSITY = 10
INITIAL_DPI = 300
INITIAL_PREVIEW_WIDTH = 960
INITIAL_PREVIEW_HEIGHT = 540
DEFAULT_OUTPUT_WIDTH = 1920
DEFAULT_OUTPUT_HEIGHT = 1080


class DrawInterface:
    """Abstract interface for drawing dots."""
    def draw_dot(self, x, y, size, shape='oval'):
        """Draw a dot at (x, y) with the given size and shape."""
        raise NotImplementedError

    def draw_image(self, image):
        """Draw a full image (for static patterns)."""
        raise NotImplementedError

    def get_size(self):
        """Return the dimensions (width, height) of the drawing area."""
        raise NotImplementedError


class CanvasDrawer(DrawInterface):
    """Drawer implementation for Tkinter Canvas."""
    def __init__(self, canvas):
        self.canvas = canvas
        self.photo_image = None  # Keep reference to prevent GC

    def draw_dot(self, x, y, size, shape='oval'):
        x1, y1, x2, y2 = x - size, y - size, x + size, y + size
        if shape == 'oval':
            self.canvas.create_oval(x1, y1, x2, y2, fill='black')
        elif shape == 'rectangle':
            self.canvas.create_rectangle(x1, y1, x2, y2, fill='black')

    def draw_image(self, image):
        self.photo_image = ImageTk.PhotoImage(image)
        self.canvas.create_image(0, 0, image=self.photo_image, anchor=tk.NW)

    def get_size(self):
        return self.canvas.winfo_width(), self.canvas.winfo_height()


class ImageDrawer(DrawInterface):
    """Drawer implementation for PIL ImageDraw."""
    def __init__(self, draw, width, height):
        self.draw = draw
        self.width = width
        self.height = height

    def draw_dot(self, x, y, size, shape='oval'):
        x1, y1, x2, y2 = x - size, y - size, x + size, y + size
        if shape == 'oval':
            self.draw.ellipse((x1, y1, x2, y2), fill='black')
        elif shape == 'rectangle':
            self.draw.rectangle((x1, y1, x2, y2), fill='black')

    def draw_image(self, image):
        # Not used for ImageDrawer in the same way, handled by caller
        pass

    def get_size(self):
        return self.width, self.height


class SchlierenApp:
    """Main application class for Schlieren Background Generator."""

    def __init__(self, root):
        self.root = root
        self.root.title("Schlieren Background Generator")

        # State
        self.current_mode = 'random'
        self.preview_image = None
        self.image_size = [INITIAL_PREVIEW_WIDTH, INITIAL_PREVIEW_HEIGHT]

        # GUI Components
        self.canvas = None
        self.linear_button = None
        self.linear_square_button = None
        self.random_button = None
        self.random_square_button = None
        self.multi_size_button = None
        self.static_button = None
        self.dot_size_scale = None
        self.dpi_var = None
        self.dpi_entry = None
        self.density_var = None
        self.density_entry = None
        self.paper_width_var = None
        self.paper_width_entry = None
        self.paper_height_var = None
        self.paper_height_entry = None
        self.width_var = None
        self.width_entry = None
        self.height_var = None
        self.height_entry = None
        self.save_button = None
        self.regenerate_button = None

        self.setup_gui()
        self.update_mode_buttons()
        self.update_output_dimensions()
        self.update_preview()

    def setup_gui(self):
        """Initialize GUI components."""
        self.setup_canvas()
        self.setup_mode_buttons()
        self.setup_controls()
        self.setup_io_fields()
        self.setup_action_buttons()

    def setup_canvas(self):
        """Setup the main canvas."""
        self.canvas = tk.Canvas(
            self.root, width=self.image_size[0], height=self.image_size[1], bg='white'
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

    def setup_mode_buttons(self):
        """Setup mode selection buttons."""
        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=5)

        # First row
        row1_frame = tk.Frame(mode_frame)
        row1_frame.pack(pady=2)
        self.linear_button = tk.Button(
            row1_frame, text='Linear Dots',
            command=lambda: self.set_mode('linear')
        )
        self.linear_button.pack(side=tk.LEFT, padx=5)
        self.linear_square_button = tk.Button(
            row1_frame, text='Linear Squares',
            command=lambda: self.set_mode('linear-square')
        )
        self.linear_square_button.pack(side=tk.LEFT, padx=5)
        self.random_button = tk.Button(
            row1_frame, text='Random Dots',
            command=lambda: self.set_mode('random')
        )
        self.random_button.pack(side=tk.LEFT, padx=5)

        # Second row
        row2_frame = tk.Frame(mode_frame)
        row2_frame.pack(pady=2)
        self.random_square_button = tk.Button(
            row2_frame, text='Random Squares',
            command=lambda: self.set_mode('random-square')
        )
        self.random_square_button.pack(side=tk.LEFT, padx=5)
        self.multi_size_button = tk.Button(
            row2_frame, text='Multi-Size Dots',
            command=lambda: self.set_mode('multi-size')
        )
        self.multi_size_button.pack(side=tk.LEFT, padx=5)
        self.static_button = tk.Button(
            row2_frame, text='Static Pattern',
            command=lambda: self.set_mode('static')
        )
        self.static_button.pack(side=tk.LEFT, padx=5)

    def setup_controls(self):
        """Setup main controls like Dot Size."""
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        self.dot_size_scale = tk.Scale(
            control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label='Dot Size',
            resolution=1, length=300, command=lambda v: self.update_preview()
        )
        self.dot_size_scale.set(INITIAL_MAX_DOT_SIZE)
        self.dot_size_scale.pack(side=tk.LEFT)

    def setup_io_fields(self):
        """Setup input/output fields like DPI, Density, Paper size."""
        # DPI and Density
        dpi_frame = tk.Frame(self.root)
        dpi_frame.pack(pady=5)

        tk.Label(dpi_frame, text="DPI (Dots Per Inch):").pack(side=tk.LEFT)
        self.dpi_var = tk.StringVar(value=str(INITIAL_DPI))
        self.dpi_entry = tk.Entry(dpi_frame, textvariable=self.dpi_var, width=6)
        self.dpi_entry.pack(side=tk.LEFT, padx=5)
        self.dpi_entry.bind("<KeyRelease>", self.update_output_dimensions)
        self.dpi_entry.bind("<FocusOut>", lambda e: self.update_preview())

        tk.Label(dpi_frame, text="Target Density (dots/sq inch):").pack(
            side=tk.LEFT, padx=(20, 0)
        )
        self.density_var = tk.StringVar(value=str(INITIAL_DENSITY))
        self.density_entry = tk.Entry(dpi_frame, textvariable=self.density_var, width=6)
        self.density_entry.pack(side=tk.LEFT, padx=5)
        self.density_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.density_entry.bind("<FocusOut>", lambda e: self.update_preview())

        # Paper size
        paper_frame = tk.Frame(self.root)
        paper_frame.pack(pady=5)

        tk.Label(paper_frame, text="Paper Width (in):").pack(side=tk.LEFT)
        self.paper_width_var = tk.StringVar(value="6.4")
        self.paper_width_entry = tk.Entry(
            paper_frame, textvariable=self.paper_width_var, width=6
        )
        self.paper_width_entry.pack(side=tk.LEFT, padx=5)
        self.paper_width_entry.bind("<KeyRelease>", self.update_output_dimensions)

        tk.Label(paper_frame, text="Paper Height (in):").pack(side=tk.LEFT)
        self.paper_height_var = tk.StringVar(value="3.6")
        self.paper_height_entry = tk.Entry(
            paper_frame, textvariable=self.paper_height_var, width=6
        )
        self.paper_height_entry.pack(side=tk.LEFT, padx=5)
        self.paper_height_entry.bind("<KeyRelease>", self.update_output_dimensions)

        # Resolution (Output)
        resolution_frame = tk.Frame(self.root)
        resolution_frame.pack(pady=5)

        tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
        self.width_var = tk.StringVar(value=str(DEFAULT_OUTPUT_WIDTH))
        self.width_entry = tk.Entry(
            resolution_frame, textvariable=self.width_var, width=6
        )
        self.width_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
        self.height_var = tk.StringVar(value=str(DEFAULT_OUTPUT_HEIGHT))
        self.height_entry = tk.Entry(
            resolution_frame, textvariable=self.height_var, width=6
        )
        self.height_entry.pack(side=tk.LEFT, padx=5)

    def setup_action_buttons(self):
        """Setup action buttons like Save and Regenerate."""
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)

        self.save_button = tk.Button(button_frame, text='Save PNG', command=self.save_image)
        self.save_button.pack(side=tk.LEFT, padx=5)
        self.regenerate_button = tk.Button(
            button_frame, text='Regenerate Pattern', command=self.update_preview
        )
        self.regenerate_button.pack(side=tk.LEFT, padx=5)

    def set_mode(self, mode):
        """Set the current pattern generation mode."""
        self.current_mode = mode
        self.update_mode_buttons()
        self.update_preview()

    def update_mode_buttons(self):
        """Update the visual state of mode buttons."""
        buttons = {
            'linear': self.linear_button,
            'linear-square': self.linear_square_button,
            'random': self.random_button,
            'random-square': self.random_square_button,
            'multi-size': self.multi_size_button,
            'static': self.static_button
        }
        for mode, btn in buttons.items():
            btn.config(relief=tk.SUNKEN if self.current_mode == mode else tk.RAISED)

    def update_output_dimensions(self, event=None):
        """Update output pixel dimensions based on paper size and DPI."""
        try:
            dpi = int(self.dpi_entry.get())
            paper_width = float(self.paper_width_entry.get())
            paper_height = float(self.paper_height_entry.get())

            new_width = int(paper_width * dpi)
            new_height = int(paper_height * dpi)

            self.width_var.set(str(new_width))
            self.height_var.set(str(new_height))
        except ValueError:
            pass  # Silently ignore invalid input during typing

    def on_canvas_resize(self, event):
        """Handle canvas resize events."""
        # Only update if the size actually changed to avoid loop
        if event.width != self.image_size[0] or event.height != self.image_size[1]:
            self.image_size[0] = event.width
            self.image_size[1] = event.height
            self.update_preview()

    def generate_pattern(self, drawer, width, height, dpi, density, dot_size):
        """
        Generate the dot pattern using the provided drawer.

        Returns:
            int: The number of dots placed (approximate for static mode).
            Image: The generated image if mode is 'static', else None.
        """
        # pylint: disable=too-many-branches, too-many-statements
        placed_dots = 0
        img = None

        if self.current_mode == 'static':
            threshold = density / (dpi * dpi)
            # Vectorized generation for performance
            # random.rand is from numpy, which is safe for non-crypto use
            binary = np.random.rand(height, width) < threshold
            img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
            placed_dots = int(threshold * width * height)
            return placed_dots, img

        # Calculate number of dots for non-static modes
        area_sq_inch = (width / dpi) * (height / dpi)
        num_dots = int(density * area_sq_inch)

        if self.current_mode == 'linear':
            linear_dpi = math.sqrt(density) if density > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    drawer.draw_dot(x, y, dot_size, 'oval')
                    placed_dots += 1

        elif self.current_mode == 'linear-square':
            linear_dpi = math.sqrt(density) if density > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    drawer.draw_dot(x, y, dot_size, 'rectangle')
                    placed_dots += 1

        elif self.current_mode == 'random-square':
            placed_dots = num_dots
            for _ in range(num_dots):
                curr_size = random.randint(max(1, dot_size - 2), dot_size)  # nosec
                half_size = curr_size
                x = random.randint(half_size, width - half_size)  # nosec
                y = random.randint(half_size, height - half_size)  # nosec
                drawer.draw_dot(x, y, curr_size, 'rectangle')

        elif self.current_mode == 'multi-size':
            placed_dots = num_dots
            dots_per_size = num_dots // 3
            remainder = num_dots % 3

            # Small dots
            small_size = max(1, int(dot_size * 0.7))
            count = dots_per_size + (1 if remainder > 0 else 0)
            for _ in range(count):
                x = random.randint(small_size, width - small_size)  # nosec
                y = random.randint(small_size, height - small_size)  # nosec
                drawer.draw_dot(x, y, small_size, 'oval')

            # Medium dots
            count = dots_per_size + (1 if remainder > 1 else 0)
            for _ in range(count):
                x = random.randint(dot_size, width - dot_size)  # nosec
                y = random.randint(dot_size, height - dot_size)  # nosec
                drawer.draw_dot(x, y, dot_size, 'oval')

            # Large dots
            large_size = int(dot_size * 1.3)
            for _ in range(dots_per_size):
                x = random.randint(large_size, width - large_size)  # nosec
                y = random.randint(large_size, height - large_size)  # nosec
                drawer.draw_dot(x, y, large_size, 'oval')

        else:  # 'random'
            placed_dots = num_dots
            for _ in range(num_dots):
                curr_size = random.randint(max(1, dot_size - 2), dot_size)  # nosec
                x = random.randint(curr_size, width - curr_size)  # nosec
                y = random.randint(curr_size, height - curr_size)  # nosec
                drawer.draw_dot(x, y, curr_size, 'oval')

        return placed_dots, None

    def update_preview(self):
        """Regenerate and display the preview on the canvas."""
        self.canvas.delete('all')
        dot_size = self.dot_size_scale.get()

        try:
            dots_per_inch = int(self.density_entry.get())
            dpi = int(self.dpi_entry.get())
        except ValueError:
            dots_per_inch = INITIAL_DENSITY
            dpi = INITIAL_DPI

        # Ensure DPI is positive to avoid division by zero
        if dpi <= 0:
            dpi = INITIAL_DPI

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        # Handle case where canvas hasn't been drawn yet
        if width <= 1:
            width = INITIAL_PREVIEW_WIDTH
        if height <= 1:
            height = INITIAL_PREVIEW_HEIGHT

        drawer = CanvasDrawer(self.canvas)
        _, img = self.generate_pattern(
            drawer, width, height, dpi, dots_per_inch, dot_size
        )

        if img:
            drawer.draw_image(img)

    def save_image(self):
        """Save the generated pattern to a file."""
        dot_size = self.dot_size_scale.get()

        try:
            dots_per_inch = int(self.density_entry.get())
            dpi = int(self.dpi_entry.get())
            width = int(self.width_entry.get())
            height = int(self.height_entry.get())
            paper_width = float(self.paper_width_entry.get())
            paper_height = float(self.paper_height_entry.get())

            if (width <= 0 or height <= 0 or paper_width <= 0 or
                    paper_height <= 0 or dpi <= 0 or dots_per_inch <= 0):
                raise ValueError("All values must be positive")
        except ValueError as e:
            messagebox.showerror("Invalid Input", f"Please enter valid numbers: {e}")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~"),
            title="Save Schlieren Background"
        )

        if not file_path:
            return

        # Scaling logic for saving:
        # In the original code, dot_size was scaled by:
        # size_scale_factor = min(width / image_size[0], height / image_size[1])
        # scaled_dot_size = max(1, int(dot_size * size_scale_factor))
        # This seems to try to maintain relative dot size from preview to output.
        # However, typically dot size in mm/inches should be constant or user defined.
        # The user input is "Dot Size" (pixels? relative?).
        # If the input is meant to be pixels at the *preview* resolution, we need to scale.
        # If it's arbitrary units, we should probably stick to the original scaling logic
        # to preserve expected behavior.

        preview_w = self.canvas.winfo_width()
        preview_h = self.canvas.winfo_height()
        # Default to initial if canvas not ready
        if preview_w <= 1:
            preview_w = INITIAL_PREVIEW_WIDTH
        if preview_h <= 1:
            preview_h = INITIAL_PREVIEW_HEIGHT

        size_scale_factor = min(width / preview_w, height / preview_h)
        scaled_dot_size = max(1, int(dot_size * size_scale_factor))

        if self.current_mode == 'static':
            # For static, generate_pattern creates the image
            # We pass a dummy drawer or None?
            # generate_pattern returns the image.
            placed_dots, img = self.generate_pattern(
                None, width, height, dpi, dots_per_inch, scaled_dot_size
            )
        else:
            img = Image.new('RGB', (width, height), 'white')
            draw = ImageDraw.Draw(img)
            drawer = ImageDrawer(draw, width, height)
            placed_dots, _ = self.generate_pattern(
                drawer, width, height, dpi, dots_per_inch, scaled_dot_size
            )

        # Quantify dots
        actual_dot_count = count_dots(img)
        output_area_sq_inch = paper_width * paper_height
        intended_density = placed_dots / output_area_sq_inch if output_area_sq_inch > 0 else 0
        actual_density = actual_dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0

        try:
            img.save(file_path, dpi=(dpi, dpi))
            messagebox.showinfo(
                "Success",
                f"Image saved to:\n{file_path}\n\n"
                f"Intended Dots: {placed_dots} ({intended_density:.2f} dots/sq inch)\n"
                f"Actual Dots: {actual_dot_count} ({actual_density:.2f} dots/sq inch)\n"
                f"Paper: {paper_width}\" x {paper_height}\"\n"
                f"DPI: {dpi}"
            )
        except Exception as e:  # pylint: disable=broad-exception-caught
            messagebox.showerror("Save Error", f"Failed to save image: {e}")


def count_dots(img):
    """Count distinct black dots in the image."""
    arr = np.array(img.convert('L'))
    binary = arr < 128
    # pylint: disable=unused-variable
    labels, num_labels = ndimage.label(binary)
    return num_labels


if __name__ == "__main__":
    root_window = tk.Tk()
    app = SchlierenApp(root_window)
    root_window.mainloop()
