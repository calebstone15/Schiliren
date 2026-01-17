"""
Schlieren Background Generator

This module provides a GUI application to generate various dot patterns
for Schlieren photography backgrounds. It supports multiple modes including
linear, random, square, multi-size, and static noise patterns.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import random
import os
import math
from abc import ABC, abstractmethod
from PIL import Image, ImageDraw, ImageTk
import numpy as np
import scipy.ndimage as ndimage

# Initial parameters
INITIAL_MAX_DOT_SIZE = 5
INITIAL_DENSITY = 10
INITIAL_DPI = 300
INITIAL_PAPER_WIDTH = 6.4
INITIAL_PAPER_HEIGHT = 3.6
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080


class DrawInterface(ABC):
    """Abstract base class for drawing operations."""

    @abstractmethod
    def draw_oval(self, x1, y1, x2, y2, fill):
        """Draw an oval."""

    @abstractmethod
    def draw_rectangle(self, x1, y1, x2, y2, fill):
        """Draw a rectangle."""

    @abstractmethod
    def draw_image(self, image):
        """Draw a PIL image."""

    @abstractmethod
    def clear(self):
        """Clear the drawing area."""

    @abstractmethod
    def get_size(self):
        """Return the size of the drawing area (width, height)."""


class CanvasDrawer(DrawInterface):
    """Implementation of DrawInterface for Tkinter Canvas."""

    def __init__(self, canvas):
        self.canvas = canvas
        self._image_ref = None  # Keep reference to prevent garbage collection

    def draw_oval(self, x1, y1, x2, y2, fill):
        self.canvas.create_oval(x1, y1, x2, y2, fill=fill)

    def draw_rectangle(self, x1, y1, x2, y2, fill):
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill)

    def draw_image(self, image):
        self._image_ref = ImageTk.PhotoImage(image)
        self.canvas.create_image(0, 0, image=self._image_ref, anchor=tk.NW)

    def clear(self):
        self.canvas.delete('all')
        self._image_ref = None

    def get_size(self):
        return self.canvas.winfo_width(), self.canvas.winfo_height()


class ImageDrawer(DrawInterface):
    """Implementation of DrawInterface for PIL Image."""

    def __init__(self, image):
        self.image = image
        self.draw = ImageDraw.Draw(image)

    def draw_oval(self, x1, y1, x2, y2, fill):
        self.draw.ellipse((x1, y1, x2, y2), fill=fill)

    def draw_rectangle(self, x1, y1, x2, y2, fill):
        self.draw.rectangle((x1, y1, x2, y2), fill=fill)

    def draw_image(self, image):
        # For ImageDrawer, we replace the underlying image content
        # This is specific to how static mode works
        self.image.paste(image)

    def clear(self):
        # Re-initialize the image to white
        self.draw.rectangle((0, 0, self.image.width, self.image.height), fill='white')

    def get_size(self):
        return self.image.size


class SchlierenApp:
    """Main application class for Schlieren Background Generator."""

    def __init__(self, root):
        self.root = root
        self.root.title("Schlieren Background Generator")

        self.current_mode = 'random'
        self.image_size = [960, 540]

        # UI Variables
        self.width_var = tk.StringVar(value=str(OUTPUT_WIDTH))
        self.height_var = tk.StringVar(value=str(OUTPUT_HEIGHT))
        self.dpi_var = tk.StringVar(value=str(INITIAL_DPI))
        self.density_var = tk.StringVar(value=str(INITIAL_DENSITY))
        self.paper_width_var = tk.StringVar(value=str(INITIAL_PAPER_WIDTH))
        self.paper_height_var = tk.StringVar(value=str(INITIAL_PAPER_HEIGHT))

        self.setup_ui()
        self.update_mode_buttons()
        self.update_output_dimensions()

        # Schedule initial preview update after mainloop starts and widgets are sized
        self.root.after(100, self.update_preview)

    def setup_ui(self):
        """Setup the GUI components."""
        self.canvas = tk.Canvas(self.root, width=self.image_size[0], height=self.image_size[1], bg='white')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda e: self.update_preview())

        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=5)

        # Mode buttons
        row1_frame = tk.Frame(mode_frame)
        row1_frame.pack(pady=2)
        self.linear_button = tk.Button(row1_frame, text='Linear Dots',
                                       command=lambda: self.set_mode('linear'))
        self.linear_button.pack(side=tk.LEFT, padx=5)
        self.linear_square_button = tk.Button(row1_frame, text='Linear Squares',
                                              command=lambda: self.set_mode('linear-square'))
        self.linear_square_button.pack(side=tk.LEFT, padx=5)
        self.random_button = tk.Button(row1_frame, text='Random Dots',
                                       command=lambda: self.set_mode('random'))
        self.random_button.pack(side=tk.LEFT, padx=5)

        row2_frame = tk.Frame(mode_frame)
        row2_frame.pack(pady=2)
        self.random_square_button = tk.Button(row2_frame, text='Random Squares',
                                              command=lambda: self.set_mode('random-square'))
        self.random_square_button.pack(side=tk.LEFT, padx=5)
        self.multi_size_button = tk.Button(row2_frame, text='Multi-Size Dots',
                                           command=lambda: self.set_mode('multi-size'))
        self.multi_size_button.pack(side=tk.LEFT, padx=5)
        self.static_button = tk.Button(row2_frame, text='Static Pattern',
                                       command=lambda: self.set_mode('static'))
        self.static_button.pack(side=tk.LEFT, padx=5)

        # Controls
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        self.dot_size_scale = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL,
                                       label='Dot Size', resolution=1, length=300,
                                       command=lambda v: self.update_preview())
        self.dot_size_scale.set(INITIAL_MAX_DOT_SIZE)
        self.dot_size_scale.pack(side=tk.LEFT)

        # DPI and Density
        dpi_frame = tk.Frame(self.root)
        dpi_frame.pack(pady=5)

        tk.Label(dpi_frame, text="DPI (Dots Per Inch):").pack(side=tk.LEFT)
        self.dpi_entry = tk.Entry(dpi_frame, textvariable=self.dpi_var, width=6)
        self.dpi_entry.pack(side=tk.LEFT, padx=5)
        self.dpi_entry.bind("<KeyRelease>", self.update_output_dimensions)
        self.dpi_entry.bind("<FocusOut>", lambda e: self.update_preview())

        tk.Label(dpi_frame, text="Target Density (dots/sq inch):").pack(side=tk.LEFT, padx=(20, 0))
        self.density_entry = tk.Entry(dpi_frame, textvariable=self.density_var, width=6)
        self.density_entry.pack(side=tk.LEFT, padx=5)
        self.density_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.density_entry.bind("<FocusOut>", lambda e: self.update_preview())

        # Paper size
        paper_frame = tk.Frame(self.root)
        paper_frame.pack(pady=5)

        tk.Label(paper_frame, text="Paper Width (in):").pack(side=tk.LEFT)
        self.paper_width_entry = tk.Entry(paper_frame, textvariable=self.paper_width_var, width=6)
        self.paper_width_entry.pack(side=tk.LEFT, padx=5)
        self.paper_width_entry.bind("<KeyRelease>", self.update_output_dimensions)

        tk.Label(paper_frame, text="Paper Height (in):").pack(side=tk.LEFT)
        self.paper_height_entry = tk.Entry(paper_frame, textvariable=self.paper_height_var, width=6)
        self.paper_height_entry.pack(side=tk.LEFT, padx=5)
        self.paper_height_entry.bind("<KeyRelease>", self.update_output_dimensions)

        # Output resolution
        resolution_frame = tk.Frame(self.root)
        resolution_frame.pack(pady=5)

        tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
        self.width_entry = tk.Entry(resolution_frame, textvariable=self.width_var, width=6)
        self.width_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
        self.height_entry = tk.Entry(resolution_frame, textvariable=self.height_var, width=6)
        self.height_entry.pack(side=tk.LEFT, padx=5)

        # Buttons
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)

        tk.Button(button_frame, text='Save PNG', command=self.save_image).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text='Regenerate Pattern',
                  command=self.update_preview).pack(side=tk.LEFT, padx=5)

    def set_mode(self, mode):
        """Set the current pattern mode."""
        self.current_mode = mode
        self.update_mode_buttons()
        self.update_preview()

    def update_mode_buttons(self):
        """Update button appearance based on current mode."""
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
        """Update output dimensions based on paper size and DPI."""
        try:
            dpi = int(self.dpi_var.get())
            paper_width = float(self.paper_width_var.get())
            paper_height = float(self.paper_height_var.get())

            new_width = int(paper_width * dpi)
            new_height = int(paper_height * dpi)

            self.width_var.set(str(new_width))
            self.height_var.set(str(new_height))
        except ValueError:
            pass

    def get_parameters(self):
        """Retrieve and validate parameters from UI."""
        try:
            dots_per_inch = float(self.density_var.get())
            dpi = int(self.dpi_var.get())
            dot_size = self.dot_size_scale.get()
        except ValueError:
            dots_per_inch = INITIAL_DENSITY
            dpi = INITIAL_DPI
            dot_size = INITIAL_MAX_DOT_SIZE
        return dots_per_inch, dpi, dot_size

    def update_preview(self):
        """Update the preview on the canvas."""
        drawer = CanvasDrawer(self.canvas)
        drawer.clear()

        dots_per_inch, dpi, dot_size = self.get_parameters()
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        # Avoid drawing if dimensions are too small (e.g. before full init)
        if width <= 1 or height <= 1:
            return

        self.generate_pattern(drawer, width, height, dot_size, dots_per_inch, dpi)

    def generate_pattern(self, drawer, width, height, dot_size, dots_per_inch, dpi):
        """Generate the pattern using the provided drawer."""
        # Calculate scaling for dots if we are in preview mode vs full size
        # However, the logic in original code seems to treat dots_per_inch relative to the area.
        # For preview, the area is calculated as (width/dpi) * (height/dpi) ?
        # In original update_preview:
        # preview_area_sq_inch = (preview_width / dpi) * (preview_height / dpi)
        # num_dots = int(dots_per_inch * preview_area_sq_inch)

        # If we are saving (ImageDrawer), width/height are output pixels.
        # If we are previewing (CanvasDrawer), width/height are canvas pixels.

        area_sq_inch = (width / dpi) * (height / dpi)
        num_dots = int(dots_per_inch * area_sq_inch)

        # For saving, dot_size needs to be scaled?
        # Original code in save_image:
        # size_scale_factor = min(width / image_size[0], height / image_size[1])
        # scaled_dot_size = max(1, int(dot_size * size_scale_factor))
        # But here generate_pattern receives the 'effective' dot_size.
        # So the caller should handle scaling logic.

        # NOTE: The original code logic for 'linear' mode in update_preview used:
        # linear_dpi = math.sqrt(dots_per_inch)
        # spacing_px = max(1, int(dpi / linear_dpi))
        # This seems consistent.

        if self.current_mode == 'linear':
            self._draw_linear(drawer, width, height, dot_size, dots_per_inch, dpi, shape='oval')
        elif self.current_mode == 'linear-square':
            self._draw_linear(drawer, width, height, dot_size, dots_per_inch, dpi, shape='rect')
        elif self.current_mode == 'random-square':
            self._draw_random(drawer, width, height, dot_size, num_dots, shape='rect')
        elif self.current_mode == 'multi-size':
            self._draw_multi_size(drawer, width, height, dot_size, num_dots)
        elif self.current_mode == 'static':
            self._draw_static(drawer, width, height, dots_per_inch, dpi)
        else:  # 'random'
            self._draw_random(drawer, width, height, dot_size, num_dots, shape='oval')

        return num_dots # Return expected number of dots

    def _draw_linear(self, drawer, width, height, dot_size, dots_per_inch, dpi, shape):
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(dpi / linear_dpi))

        for x in range(0, width, spacing_px):
            for y in range(0, height, spacing_px):
                if shape == 'oval':
                    drawer.draw_oval(x - dot_size, y - dot_size,
                                     x + dot_size, y + dot_size, fill='black')
                else:
                    drawer.draw_rectangle(x - dot_size, y - dot_size,
                                          x + dot_size, y + dot_size, fill='black')

    def _draw_random(self, drawer, width, height, dot_size, num_dots, shape):
        for _ in range(num_dots):
            # random.randint is standard usage here
            current_dot_size = random.randint(max(1, dot_size - 2), dot_size) # nosec
            x = random.randint(0, width) # nosec
            y = random.randint(0, height) # nosec

            if shape == 'oval':
                drawer.draw_oval(x - current_dot_size, y - current_dot_size,
                                 x + current_dot_size, y + current_dot_size, fill='black')
            else:
                drawer.draw_rectangle(x - current_dot_size, y - current_dot_size,
                                      x + current_dot_size, y + current_dot_size, fill='black')

    def _draw_multi_size(self, drawer, width, height, dot_size, num_dots):
        dots_per_size = num_dots // 3
        remainder = num_dots % 3

        # Sizes
        small_size = max(1, int(dot_size * 0.7)) if isinstance(drawer, ImageDrawer) else max(1, dot_size - 2)
        medium_size = dot_size
        large_size = int(dot_size * 1.3) if isinstance(drawer, ImageDrawer) else dot_size + 2

        sizes = [
            (small_size, dots_per_size + (1 if remainder > 0 else 0)),
            (medium_size, dots_per_size + (1 if remainder > 1 else 0)),
            (large_size, dots_per_size)
        ]

        for size, count in sizes:
            for _ in range(count):
                x = random.randint(size, width - size) # nosec
                y = random.randint(size, height - size) # nosec
                drawer.draw_oval(x - size, y - size, x + size, y + size, fill='black')

    def _draw_static(self, drawer, width, height, dots_per_inch, dpi):
        threshold = dots_per_inch / (dpi * dpi)
        # Vectorized generation
        binary = np.random.rand(height, width) < threshold
        static_img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
        drawer.draw_image(static_img)

    def save_image(self):
        """Save the generated pattern to a file."""
        try:
            dots_per_inch, dpi, dot_size = self.get_parameters()
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            paper_width = float(self.paper_width_var.get())
            paper_height = float(self.paper_height_var.get())

            if width <= 0 or height <= 0:
                raise ValueError("Dimensions must be positive")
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

        img = Image.new('RGB', (width, height), 'white')
        drawer = ImageDrawer(img)

        # Calculate scaled dot size for output
        # Use initial image size as reference for scaling ratio logic from original code
        # size_scale_factor = min(width / 960, height / 540)
        # But wait, original code used current canvas size.
        # Let's check original code:
        # size_scale_factor = min(width / image_size[0], height / image_size[1])
        # image_size was updated in update_preview to be canvas size.

        # It's better to relate dot_size to DPI or just use it as pixels if logic implies.
        # Original code logic: scaled_dot_size = max(1, int(dot_size * size_scale_factor))
        # If dot_size is "pixels on screen", then for print we might want to scale it.
        # But wait, "dot_size" slider 1-10.

        # Let's approximate the scaling behavior.
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        if canvas_width > 0 and canvas_height > 0:
            size_scale_factor = min(width / canvas_width, height / canvas_height)
        else:
            size_scale_factor = 1.0

        scaled_dot_size = max(1, int(dot_size * size_scale_factor))

        # Call generate_pattern
        self.generate_pattern(drawer, width, height, scaled_dot_size, dots_per_inch, dpi)

        # Post-processing / Stats
        output_area_sq_inch = paper_width * paper_height
        intended_dots = int(dots_per_inch * output_area_sq_inch)

        # Count actual dots
        actual_dot_count = self.count_dots(img)

        intended_density = intended_dots / output_area_sq_inch if output_area_sq_inch > 0 else 0
        actual_density = actual_dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0

        try:
            img.save(file_path, dpi=(dpi, dpi))
            messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\n"
                                f"Intended Dots: {intended_dots} ({intended_density:.2f} dots/sq inch)\n"
                                f"Actual Dots: {actual_dot_count} ({actual_density:.2f} dots/sq inch)\n"
                                f"Paper: {paper_width}\" x {paper_height}\"\n"
                                f"DPI: {dpi}")
        except Exception as e:
             # pylint: disable=broad-exception-caught
            messagebox.showerror("Save Error", f"Failed to save image: {e}")

    def count_dots(self, img):
        """Count distinct black dots in the image."""
        arr = np.array(img.convert('L'))
        binary = arr < 128
        _, num_labels = ndimage.label(binary)
        return num_labels


if __name__ == "__main__":
    root_window = tk.Tk()
    app = SchlierenApp(root_window)
    root_window.mainloop()
