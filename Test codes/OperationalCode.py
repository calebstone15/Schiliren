"""
Schlieren Background Generator
==============================

This application generates various dot patterns for Schlieren photography backgrounds.
It supports multiple modes (Linear, Random, Multi-size, Static) and allows saving
the generated pattern as a PNG file with specified DPI and dimensions.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import random
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageTk
import scipy.ndimage as ndimage  # Requires: pip install scipy

# pylint: disable=too-many-lines
# pylint: disable=too-many-instance-attributes


class DrawInterface:
    """Abstract interface for drawing operations to unify Canvas and ImageDraw."""
    def draw_oval(self, x1, y1, x2, y2, color):
        """Draw an oval."""
        raise NotImplementedError

    def draw_rectangle(self, x1, y1, x2, y2, color):
        """Draw a rectangle."""
        raise NotImplementedError

    def draw_image(self, image, width, height):
        """Draw an image."""
        raise NotImplementedError

    def get_size(self):
        """Return (width, height) of the drawing area."""
        raise NotImplementedError


class CanvasDrawer(DrawInterface):
    """Drawer implementation for tkinter Canvas."""
    def __init__(self, canvas):
        self.canvas = canvas

    def draw_oval(self, x1, y1, x2, y2, color):
        self.canvas.create_oval(x1, y1, x2, y2, fill=color)

    def draw_rectangle(self, x1, y1, x2, y2, color):
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color)

    def draw_image(self, image, width, height):
        # We need to keep a reference to the image to prevent garbage collection
        # This is handled by the caller or a separate mechanism in App
        self.canvas.create_image(0, 0, image=image, anchor=tk.NW)

    def get_size(self):
        return self.canvas.winfo_width(), self.canvas.winfo_height()


class ImageDrawer(DrawInterface):
    """Drawer implementation for PIL ImageDraw."""
    def __init__(self, draw, width, height):
        self.draw = draw
        self.width = width
        self.height = height

    def draw_oval(self, x1, y1, x2, y2, color):
        self.draw.ellipse((x1, y1, x2, y2), fill=color)

    def draw_rectangle(self, x1, y1, x2, y2, color):
        self.draw.rectangle((x1, y1, x2, y2), fill=color)

    def draw_image(self, image, width, height):
        pass

    def get_size(self):
        return self.width, self.height


class SchlierenApp:
    """
    Main application class for Schlieren Background Generator.
    Encapsulates state and logic to avoid global variables.
    """

    def __init__(self, root_window):
        self.root = root_window
        self.root.title("Schlieren Background Generator")

        # Initial parameters
        self.initial_max_dot_size = 5
        self.initial_density = 10
        self.initial_dpi = 300
        self.image_size = [960, 540]
        self.output_width = 1920
        self.output_height = 1080
        self.current_mode = 'random'
        self.preview_image_ref = None  # To hold reference to ImageTk

        self._init_ui()
        self._update_mode_buttons()
        self.update_output_dimensions()
        self.update_preview()

    def _init_ui(self):
        """Initialize the user interface."""
        self.canvas = tk.Canvas(self.root, width=self.image_size[0],
                                height=self.image_size[1], bg='white')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=5)

        # Mode buttons
        self.buttons = {}
        row1 = tk.Frame(mode_frame)
        row1.pack(pady=2)
        self._create_mode_button(row1, 'Linear Dots', 'linear')
        self._create_mode_button(row1, 'Linear Squares', 'linear-square')
        self._create_mode_button(row1, 'Random Dots', 'random')

        row2 = tk.Frame(mode_frame)
        row2.pack(pady=2)
        self._create_mode_button(row2, 'Random Squares', 'random-square')
        self._create_mode_button(row2, 'Multi-Size Dots', 'multi-size')
        self._create_mode_button(row2, 'Static Pattern', 'static')

        # Controls
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        self.dot_size_scale = tk.Scale(control_frame, from_=1, to=10,
                                       orient=tk.HORIZONTAL, label='Dot Size',
                                       resolution=1, length=300,
                                       command=lambda x: self.update_preview())
        self.dot_size_scale.set(self.initial_max_dot_size)
        self.dot_size_scale.pack(side=tk.LEFT)

        # DPI and Density
        dpi_frame = tk.Frame(self.root)
        dpi_frame.pack(pady=5)

        tk.Label(dpi_frame, text="DPI (Dots Per Inch):").pack(side=tk.LEFT)
        self.dpi_var = tk.StringVar(value=str(self.initial_dpi))
        self.dpi_entry = tk.Entry(dpi_frame, textvariable=self.dpi_var, width=6)
        self.dpi_entry.pack(side=tk.LEFT, padx=5)
        self.dpi_entry.bind("<KeyRelease>", self.update_output_dimensions)
        self.dpi_entry.bind("<FocusOut>", lambda e: self.update_preview())

        tk.Label(dpi_frame, text="Target Density (dots/sq inch):").pack(side=tk.LEFT, padx=(20, 0))
        self.density_var = tk.StringVar(value=str(self.initial_density))
        self.density_entry = tk.Entry(dpi_frame, textvariable=self.density_var, width=6)
        self.density_entry.pack(side=tk.LEFT, padx=5)
        self.density_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.density_entry.bind("<FocusOut>", lambda e: self.update_preview())

        # Paper Size
        paper_frame = tk.Frame(self.root)
        paper_frame.pack(pady=5)

        tk.Label(paper_frame, text="Paper Width (in):").pack(side=tk.LEFT)
        self.paper_width_var = tk.StringVar(value="6.4")
        self.paper_width_entry = tk.Entry(paper_frame,
                                          textvariable=self.paper_width_var, width=6)
        self.paper_width_entry.pack(side=tk.LEFT, padx=5)
        self.paper_width_entry.bind("<KeyRelease>", self.update_output_dimensions)

        tk.Label(paper_frame, text="Paper Height (in):").pack(side=tk.LEFT)
        self.paper_height_var = tk.StringVar(value="3.6")
        self.paper_height_entry = tk.Entry(paper_frame,
                                           textvariable=self.paper_height_var, width=6)
        self.paper_height_entry.pack(side=tk.LEFT, padx=5)
        self.paper_height_entry.bind("<KeyRelease>", self.update_output_dimensions)

        # Output Resolution (calculated)
        resolution_frame = tk.Frame(self.root)
        resolution_frame.pack(pady=5)

        tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
        self.width_var = tk.StringVar(value=str(self.output_width))
        self.width_entry = tk.Entry(resolution_frame, textvariable=self.width_var, width=6)
        self.width_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
        self.height_var = tk.StringVar(value=str(self.output_height))
        self.height_entry = tk.Entry(resolution_frame, textvariable=self.height_var, width=6)
        self.height_entry.pack(side=tk.LEFT, padx=5)

        # Action Buttons
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)

        tk.Button(button_frame, text='Save PNG',
                  command=self.save_image).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text='Regenerate Pattern',
                  command=self.update_preview).pack(side=tk.LEFT, padx=5)

    def _create_mode_button(self, parent, text, mode):
        btn = tk.Button(parent, text=text, command=lambda: self.set_mode(mode))
        btn.pack(side=tk.LEFT, padx=5)
        self.buttons[mode] = btn

    def set_mode(self, mode):
        """Set the current pattern generation mode."""
        self.current_mode = mode
        self._update_mode_buttons()
        self.update_preview()

    def _update_mode_buttons(self):
        for mode, btn in self.buttons.items():
            btn.config(relief=tk.SUNKEN if self.current_mode == mode else tk.RAISED)

    def on_canvas_resize(self, event):
        """Handle canvas resize event."""
        # pylint: disable=unused-argument
        self.update_preview()

    def update_output_dimensions(self, event=None):
        """Update output dimensions based on paper size and DPI."""
        # pylint: disable=unused-argument
        try:
            dpi = int(self.dpi_entry.get())
            paper_width_inch = float(self.paper_width_entry.get())
            paper_height_inch = float(self.paper_height_entry.get())

            new_width = int(paper_width_inch * dpi)
            new_height = int(paper_height_inch * dpi)

            self.width_var.set(str(new_width))
            self.height_var.set(str(new_height))
        except ValueError:
            pass

    def get_parameters(self):
        """Retrieve current parameters from UI."""
        try:
            return {
                'dots_per_inch': int(self.density_entry.get()),
                'dpi': int(self.dpi_entry.get()),
                'dot_size': self.dot_size_scale.get(),
                'output_width': int(self.width_var.get()),
                'output_height': int(self.height_var.get()),
                'paper_width': float(self.paper_width_entry.get()),
                'paper_height': float(self.paper_height_entry.get())
            }
        except ValueError:
            # Return defaults or handle error
            return {
                'dots_per_inch': self.initial_density,
                'dpi': self.initial_dpi,
                'dot_size': self.initial_max_dot_size,
                'output_width': 1920,
                'output_height': 1080,
                'paper_width': 6.4,
                'paper_height': 3.6
            }

    def generate_pattern(self, drawer, width, height, params, base_dot_size=None):
        """
        Core logic to generate patterns.
        Adapts to the 'drawer' interface.
        """
        # pylint: disable=too-many-locals, too-many-branches, too-many-statements
        dots_per_inch = params['dots_per_inch']
        dpi = params['dpi']
        # If base_dot_size is not provided, use params['dot_size']
        if base_dot_size is None:
            base_dot_size = params['dot_size']

        area_sq_inch = (width / dpi) * (height / dpi)
        num_dots = int(dots_per_inch * area_sq_inch)

        if self.current_mode == 'linear':
            linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    drawer.draw_oval(x - base_dot_size, y - base_dot_size,
                                     x + base_dot_size, y + base_dot_size, 'black')

        elif self.current_mode == 'linear-square':
            linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    drawer.draw_rectangle(x - base_dot_size, y - base_dot_size,
                                          x + base_dot_size, y + base_dot_size, 'black')

        elif self.current_mode == 'random-square':
            for _ in range(num_dots):
                current_dot_size = random.randint(max(1, base_dot_size - 2), base_dot_size)  # nosec B311
                x = random.randint(current_dot_size, width - current_dot_size)  # nosec B311
                y = random.randint(current_dot_size, height - current_dot_size)  # nosec B311
                drawer.draw_rectangle(x - current_dot_size, y - current_dot_size,
                                      x + current_dot_size, y + current_dot_size, 'black')

        elif self.current_mode == 'multi-size':
            small_size = max(1, int(base_dot_size * 0.7))
            medium_size = base_dot_size
            large_size = int(base_dot_size * 1.3)

            dots_per_size = num_dots // 3
            remainder = num_dots % 3

            sizes = [(small_size, dots_per_size + (1 if remainder > 0 else 0)),
                     (medium_size, dots_per_size + (1 if remainder > 1 else 0)),
                     (large_size, dots_per_size)]

            for size, count in sizes:
                for _ in range(count):
                    x = random.randint(size, width - size)  # nosec B311
                    y = random.randint(size, height - size)  # nosec B311
                    drawer.draw_oval(x - size, y - size,
                                     x + size, y + size, 'black')

        elif self.current_mode == 'static':
            # Static mode is special; it generates a full image
            threshold = dots_per_inch / (dpi * dpi)
            # nosec B311
            binary = np.random.rand(height, width) < threshold
            img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
            return img

        else:  # 'random'
            for _ in range(num_dots):
                current_dot_size = random.randint(max(1, base_dot_size - 2), base_dot_size)  # nosec B311
                x = random.randint(current_dot_size, width - current_dot_size)  # nosec B311
                y = random.randint(current_dot_size, height - current_dot_size)  # nosec B311
                drawer.draw_oval(x - current_dot_size, y - current_dot_size,
                                 x + current_dot_size, y + current_dot_size, 'black')
        return None

    def update_preview(self):
        """Update the canvas preview."""
        self.canvas.delete('all')
        self.preview_image_ref = None

        params = self.get_parameters()
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        # Check for valid dimensions
        if width <= 1 or height <= 1:
            return

        drawer = CanvasDrawer(self.canvas)
        img = self.generate_pattern(drawer, width, height, params)

        if img and self.current_mode == 'static':
            self.preview_image_ref = ImageTk.PhotoImage(img)
            self.canvas.create_image(0, 0, image=self.preview_image_ref, anchor=tk.NW)

    def save_image(self):
        """Save the generated pattern to a file."""
        # pylint: disable=too-many-locals
        params = self.get_parameters()

        if params['output_width'] <= 0 or params['output_height'] <= 0:
            messagebox.showerror("Invalid Input", "Dimensions must be positive")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~"),
            title="Save Schlieren Background"
        )

        if not file_path:
            return

        img = Image.new('RGB', (params['output_width'], params['output_height']), 'white')

        width_ratio = params['output_width'] / max(1, self.canvas.winfo_width())
        height_ratio = params['output_height'] / max(1, self.canvas.winfo_height())
        scale_factor = min(width_ratio, height_ratio)
        scaled_dot_size = max(1, int(params['dot_size'] * scale_factor))

        if self.current_mode == 'static':
            # Static handles its own generation based on DPI/density
            img = self.generate_pattern(None, params['output_width'], params['output_height'],
                                        params, base_dot_size=scaled_dot_size)
        else:
            draw = ImageDraw.Draw(img)
            drawer = ImageDrawer(draw, params['output_width'], params['output_height'])
            self.generate_pattern(drawer, params['output_width'], params['output_height'],
                                  params, base_dot_size=scaled_dot_size)

        # Count dots
        actual_dot_count = self.count_dots(img)
        output_area = params['paper_width'] * params['paper_height']
        actual_density = actual_dot_count / output_area if output_area > 0 else 0
        intended_dots = int(params['dots_per_inch'] * output_area)

        try:
            img.save(file_path, dpi=(params['dpi'], params['dpi']))
            messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\n"
                                f"Intended Dots: {intended_dots}\n"
                                f"Actual Dots: {actual_dot_count} "
                                f"({actual_density:.2f} dots/sq inch)\n"
                                f"DPI: {params['dpi']}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save image: {e}")

    @staticmethod
    def count_dots(img):
        """Count connected components (dots) in the image."""
        arr = np.array(img.convert('L'))
        binary = arr < 128
        _, num_labels = ndimage.label(binary)
        return num_labels


if __name__ == "__main__":
    root = tk.Tk()
    app = SchlierenApp(root)
    root.mainloop()
