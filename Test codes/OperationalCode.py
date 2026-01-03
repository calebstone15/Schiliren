"""
Schlieren Background Generator

This module provides a GUI application to generate various dot patterns
for Schlieren photography backgrounds. It allows users to customize
dot density, size, and pattern type, and save the result as a PNG image.
"""

import math
import os
import random
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageTk


class SchlierenApp:
    """
    Main application class for the Schlieren Background Generator.
    """
    # Default parameters
    INITIAL_MAX_DOT_SIZE = 5
    INITIAL_DENSITY = 10
    INITIAL_DPI = 300
    DEFAULT_OUTPUT_WIDTH = 1920
    DEFAULT_OUTPUT_HEIGHT = 1080

    def __init__(self, root_window):
        self.root = root_window
        self.root.title("Schlieren Background Generator")

        # State variables
        self.current_mode = 'random'
        self.preview_image = None
        self.image_size = [960, 540]

        # UI Components (initialized in _setup_ui)
        self.canvas = None
        self.buttons = {}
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

        # UI Setup
        self._setup_ui()

        # Initialize defaults
        self.update_mode_buttons()
        self.update_output_dimensions()
        self.update_preview()

    def _setup_ui(self):
        """Initializes the User Interface components."""
        self.canvas = tk.Canvas(self.root, width=self.image_size[0], height=self.image_size[1],
                                bg='white')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

        # Mode Buttons
        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=5)

        row1_frame = tk.Frame(mode_frame)
        row1_frame.pack(pady=2)
        
        # Use a list of tuples to define buttons: (Text, Mode, ParentFrame)
        # Note: row2_frame is created later, so we use placeholders initially
        row2_frame = tk.Frame(mode_frame)
        
        modes = [
            ('Linear Dots', 'linear', row1_frame),
            ('Linear Squares', 'linear-square', row1_frame),
            ('Random Dots', 'random', row1_frame),
            ('Random Squares', 'random-square', row2_frame),
            ('Multi-Size Dots', 'multi-size', row2_frame),
            ('Static Pattern', 'static', row2_frame)
        ]

        row2_frame.pack(pady=2)

        for text, mode, frame in modes:
            btn = tk.Button(frame, text=text, command=lambda m=mode: self.set_mode(m))
            btn.pack(side=tk.LEFT, padx=5)
            self.buttons[mode] = btn

        # Controls
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        self.dot_size_scale = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL,
                                       label='Dot Size', resolution=1, length=300,
                                       command=lambda e: self.update_preview())
        self.dot_size_scale.set(self.INITIAL_MAX_DOT_SIZE)
        self.dot_size_scale.pack(side=tk.LEFT)

        # DPI and Density
        dpi_frame = tk.Frame(self.root)
        dpi_frame.pack(pady=5)

        tk.Label(dpi_frame, text="DPI (Dots Per Inch):").pack(side=tk.LEFT)
        self.dpi_var = tk.StringVar(value=str(self.INITIAL_DPI))
        self.dpi_entry = tk.Entry(dpi_frame, textvariable=self.dpi_var, width=6)
        self.dpi_entry.pack(side=tk.LEFT, padx=5)
        self.dpi_entry.bind("<KeyRelease>", self.update_output_dimensions)
        self.dpi_entry.bind("<FocusOut>", lambda e: self.update_preview())

        tk.Label(dpi_frame, text="Target Density (dots/sq inch):").pack(side=tk.LEFT, padx=(20, 0))
        self.density_var = tk.StringVar(value=str(self.INITIAL_DENSITY))
        self.density_entry = tk.Entry(dpi_frame, textvariable=self.density_var, width=6)
        self.density_entry.pack(side=tk.LEFT, padx=5)
        self.density_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.density_entry.bind("<FocusOut>", lambda e: self.update_preview())

        # Paper Size
        paper_frame = tk.Frame(self.root)
        paper_frame.pack(pady=5)

        tk.Label(paper_frame, text="Paper Width (in):").pack(side=tk.LEFT)
        self.paper_width_var = tk.StringVar(value="6.4")
        self.paper_width_entry = tk.Entry(paper_frame, textvariable=self.paper_width_var, width=6)
        self.paper_width_entry.pack(side=tk.LEFT, padx=5)
        self.paper_width_entry.bind("<KeyRelease>", self.update_output_dimensions)

        tk.Label(paper_frame, text="Paper Height (in):").pack(side=tk.LEFT)
        self.paper_height_var = tk.StringVar(value="3.6")
        self.paper_height_entry = tk.Entry(paper_frame, textvariable=self.paper_height_var,
                                           width=6)
        self.paper_height_entry.pack(side=tk.LEFT, padx=5)
        self.paper_height_entry.bind("<KeyRelease>", self.update_output_dimensions)

        # Output Resolution Info
        resolution_frame = tk.Frame(self.root)
        resolution_frame.pack(pady=5)

        tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
        self.width_var = tk.StringVar(value=str(self.DEFAULT_OUTPUT_WIDTH))
        self.width_entry = tk.Entry(resolution_frame, textvariable=self.width_var, width=6)
        self.width_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
        self.height_var = tk.StringVar(value=str(self.DEFAULT_OUTPUT_HEIGHT))
        self.height_entry = tk.Entry(resolution_frame, textvariable=self.height_var, width=6)
        self.height_entry.pack(side=tk.LEFT, padx=5)

        # Action Buttons
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)

        save_button = tk.Button(button_frame, text='Save PNG', command=self.save_image)
        save_button.pack(side=tk.LEFT, padx=5)
        regenerate_button = tk.Button(button_frame, text='Regenerate Pattern',
                                      command=self.update_preview)
        regenerate_button.pack(side=tk.LEFT, padx=5)

    def set_mode(self, mode):
        """Sets the current pattern generation mode."""
        self.current_mode = mode
        self.update_mode_buttons()
        self.update_preview()

    def update_mode_buttons(self):
        """Updates the visual state of mode buttons."""
        for mode, btn in self.buttons.items():
            btn.config(relief=tk.SUNKEN if self.current_mode == mode else tk.RAISED)

    def on_canvas_resize(self, event):
        """Handles canvas resize events."""
        # pylint: disable=unused-argument
        self.update_preview()

    def get_params(self):
        """
        Retrieves and validates current parameters from the UI.
        Returns a dictionary of parameters or None if validation fails.
        """
        try:
            dots_per_inch = float(self.density_entry.get())
            dpi = int(self.dpi_entry.get())
            dot_size = self.dot_size_scale.get()

            # Handle empty paper size entries gracefully
            try:
                paper_width = float(self.paper_width_entry.get())
                paper_height = float(self.paper_height_entry.get())
            except ValueError:
                paper_width = 0
                paper_height = 0

            return {
                'dots_per_inch': dots_per_inch,
                'dpi': dpi,
                'dot_size': dot_size,
                'paper_width': paper_width,
                'paper_height': paper_height
            }
        except ValueError:
            return None

    def _draw_shape(self, drawer, x, y, r, shape, is_preview):
        """Helper to draw a shape on either Canvas or ImageDraw."""
        x0, y0, x1, y1 = x - r, y - r, x + r, y + r
        if is_preview:
            if shape == 'oval':
                drawer.create_oval(x0, y0, x1, y1, fill='black')
            else:
                drawer.create_rectangle(x0, y0, x1, y1, fill='black')
        else:
            if shape == 'oval':
                drawer.ellipse((x0, y0, x1, y1), fill='black')
            else:
                drawer.rectangle((x0, y0, x1, y1), fill='black')

    def generate_pattern(self, drawer, width, height, params, is_preview=True):
        """
        Generates the pattern on the given drawer (Canvas or ImageDraw).
        Returns: int: Number of dots placed
        """
        mode = self.current_mode
        dpi = params['dpi']
        dots_per_inch = params['dots_per_inch']
        base_dot_size = params['dot_size']

        # Determine dot size
        if not is_preview:
            scale_x = width / self.image_size[0] if self.image_size[0] > 0 else 1
            scale_y = height / self.image_size[1] if self.image_size[1] > 0 else 1
            scale = min(scale_x, scale_y)
            dot_size = max(1, int(base_dot_size * scale))
        else:
            dot_size = base_dot_size

        area_sq_inch = (width / dpi) * (height / dpi)
        num_dots = int(dots_per_inch * area_sq_inch)
        placed_dots = 0

        if mode in ('linear', 'linear-square'):
            linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            shape = 'oval' if mode == 'linear' else 'rect'
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    self._draw_shape(drawer, x, y, dot_size, shape, is_preview)
                    placed_dots += 1

        elif mode == 'random-square':
            placed_dots = num_dots
            for _ in range(num_dots):
                current_size = random.randint(max(1, dot_size - 2), dot_size)
                x = random.randint(current_size, width - current_size)
                y = random.randint(current_size, height - current_size)
                self._draw_shape(drawer, x, y, current_size, 'rect', is_preview)

        elif mode == 'multi-size':
            placed_dots = num_dots
            dots_per_size = num_dots // 3
            remainder = num_dots % 3
            sizes = [
                (max(1, int(dot_size * 0.7)), dots_per_size + (1 if remainder > 0 else 0)),
                (dot_size, dots_per_size + (1 if remainder > 1 else 0)),
                (int(dot_size * 1.3), dots_per_size)
            ]
            for size, count in sizes:
                for _ in range(count):
                    x = random.randint(size, width - size)
                    y = random.randint(size, height - size)
                    self._draw_shape(drawer, x, y, size, 'oval', is_preview)

        elif mode == 'static':
            if is_preview:
                threshold = dots_per_inch / (dpi * dpi)
                binary = np.random.rand(height, width) < threshold
                static_img = Image.fromarray(255 * (1 - binary.astype(np.uint8)),
                                             'L').convert('RGB')
                self.preview_image = ImageTk.PhotoImage(static_img)
                drawer.create_image(0, 0, image=self.preview_image, anchor=tk.NW)
            placed_dots = int((dots_per_inch / (dpi * dpi)) * width * height)

        else:  # random
            placed_dots = num_dots
            for _ in range(num_dots):
                current_size = random.randint(max(1, dot_size - 2), dot_size)
                x = random.randint(current_size, width - current_size)
                y = random.randint(current_size, height - current_size)
                self._draw_shape(drawer, x, y, current_size, 'oval', is_preview)

        return placed_dots

    def update_preview(self, val=None):
        """Updates the preview canvas."""
        # pylint: disable=unused-argument
        self.canvas.delete('all')
        self.preview_image = None

        params = self.get_params()
        if not params:
            # Use defaults if invalid
            params = {
                'dots_per_inch': self.INITIAL_DENSITY,
                'dpi': self.INITIAL_DPI,
                'dot_size': self.dot_size_scale.get()
            }

        preview_width = self.canvas.winfo_width()
        preview_height = self.canvas.winfo_height()

        # Avoid generating on zero size (startup)
        if preview_width <= 1 or preview_height <= 1:
            preview_width = 960
            preview_height = 540

        self.image_size = [preview_width, preview_height]

        self.generate_pattern(self.canvas, preview_width, preview_height, params, is_preview=True)
        self.update_output_dimensions()

    def update_output_dimensions(self, event=None):
        """Updates the output dimension fields based on paper size and DPI."""
        # pylint: disable=unused-argument
        try:
            dpi = int(self.dpi_entry.get())
            paper_width = float(self.paper_width_entry.get())
            paper_height = float(self.paper_height_entry.get())

            new_width = int(paper_width * dpi)
            new_height = int(paper_height * dpi)

            self.width_var.set(str(new_width))
            self.height_var.set(str(new_height))
        except ValueError:
            pass

    @staticmethod
    def count_dots(img):
        """Counts connected components (dots) in the image."""
        arr = np.array(img.convert('L'))
        binary = arr < 128
        _, num_labels = ndimage.label(binary)
        return num_labels

    def save_image(self):
        """Generates and saves the final image."""
        params = self.get_params()
        if not params:
            messagebox.showerror("Invalid Input", "Please enter valid numbers.")
            return

        try:
            width = int(self.width_entry.get())
            height = int(self.height_entry.get())
            if width <= 0 or height <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Input", "Invalid output dimensions.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~"),
            title="Save Schlieren Background"
        )
        if not file_path:
            return

        # Special handling for static mode to be efficient
        if self.current_mode == 'static':
            threshold = params['dots_per_inch'] / (params['dpi'] ** 2)
            binary = np.random.rand(height, width) < threshold
            img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
            placed_dots = int(threshold * width * height)
        else:
            img = Image.new('RGB', (width, height), 'white')
            draw = ImageDraw.Draw(img)
            placed_dots = self.generate_pattern(draw, width, height, params, is_preview=False)

        # Verify stats
        actual_dots = self.count_dots(img)
        area_sq_inch = (width / params['dpi']) * (height / params['dpi'])
        intended_density = placed_dots / area_sq_inch if area_sq_inch > 0 else 0
        actual_density = actual_dots / area_sq_inch if area_sq_inch > 0 else 0

        try:
            img.save(file_path, dpi=(params['dpi'], params['dpi']))
            messagebox.showinfo("Success",
                                f"Image saved to:\n{file_path}\n\n"
                                f"Intended Dots: {placed_dots} ({intended_density:.2f} dots/sq in)\n"
                                f"Actual Dots: {actual_dots} ({actual_density:.2f} dots/sq in)\n"
                                f"Paper: {params['paper_width']}\" x {params['paper_height']}\"\n"
                                f"DPI: {params['dpi']}")
        except (IOError, OSError) as e:
            messagebox.showerror("Save Error", f"Failed to save image: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = SchlierenApp(root)
    root.mainloop()
