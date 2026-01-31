"""
Schlieren Background Generator
Generates various dot patterns for Schlieren photography backgrounds.
"""
# pylint: disable=invalid-name
# pylint: disable=too-many-instance-attributes

import tkinter as tk
from tkinter import filedialog, messagebox
import random
import os
import math
from abc import ABC, abstractmethod
from PIL import Image, ImageDraw, ImageTk
import numpy as np
from scipy import ndimage

# Constants
INITIAL_MAX_DOT_SIZE = 5
INITIAL_DENSITY = 10
INITIAL_DPI = 300
DEFAULT_IMAGE_SIZE = (960, 540)
DEFAULT_OUTPUT_WIDTH = 1920
DEFAULT_OUTPUT_HEIGHT = 1080

class DrawInterface(ABC):
    """Abstract interface for drawing operations."""

    @abstractmethod
    def draw_oval(self, x, y, radius):
        """Draw an oval (circle)."""

    @abstractmethod
    def draw_rectangle(self, x, y, half_size):
        """Draw a rectangle (square)."""

    @abstractmethod
    def clear(self):
        """Clear the drawing area."""

class CanvasDrawer(DrawInterface):
    """Implementation of DrawInterface for Tkinter Canvas."""

    def __init__(self, canvas):
        self.canvas = canvas

    def draw_oval(self, x, y, radius):
        self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill='black')

    def draw_rectangle(self, x, y, half_size):
        self.canvas.create_rectangle(x - half_size, y - half_size, x + half_size, y + half_size, fill='black')

    def clear(self):
        self.canvas.delete('all')

class ImageDrawer(DrawInterface):
    """Implementation of DrawInterface for PIL ImageDraw."""

    def __init__(self, draw):
        self.draw = draw

    def draw_oval(self, x, y, radius):
        self.draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill='black')

    def draw_rectangle(self, x, y, half_size):
        self.draw.rectangle((x - half_size, y - half_size, x + half_size, y + half_size), fill='black')

    def clear(self):
        # Not needed for new image, but for interface consistency
        pass

class SchlierenApp:
    """Main application class for Schlieren Background Generator."""

    def __init__(self, master):
        self.root = master
        self.root.title("Schlieren Background Generator")

        # State
        self.current_mode = 'random'
        self.preview_image = None  # Store PhotoImage to prevent garbage collection

        # UI Variables
        self.dot_size_scale = None
        self.dpi_var = tk.StringVar(value=str(INITIAL_DPI))
        self.density_var = tk.StringVar(value=str(INITIAL_DENSITY))
        self.paper_width_var = tk.StringVar(value="6.4")
        self.paper_height_var = tk.StringVar(value="3.6")
        self.width_var = tk.StringVar(value=str(DEFAULT_OUTPUT_WIDTH))
        self.height_var = tk.StringVar(value=str(DEFAULT_OUTPUT_HEIGHT))

        # UI Components
        self.canvas = None
        self.dpi_entry = None
        self.density_entry = None
        self.paper_width_entry = None
        self.paper_height_entry = None
        self.width_entry = None
        self.height_entry = None

        # Mode buttons
        self.mode_buttons = {}

        self._setup_ui()

        # Initial calls
        self.update_mode_buttons()
        self.update_output_dimensions()
        self.update_preview()

    def _setup_ui(self):
        """Initialize the user interface."""
        self.canvas = tk.Canvas(
            self.root,
            width=DEFAULT_IMAGE_SIZE[0],
            height=DEFAULT_IMAGE_SIZE[1],
            bg='white'
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=5)

        # Mode buttons
        modes = [
            ('Linear Dots', 'linear', 0),
            ('Linear Squares', 'linear-square', 0),
            ('Random Dots', 'random', 0),
            ('Random Squares', 'random-square', 1),
            ('Multi-Size Dots', 'multi-size', 1),
            ('Static Pattern', 'static', 1)
        ]

        row_frames = [tk.Frame(mode_frame), tk.Frame(mode_frame)]
        for frame in row_frames:
            frame.pack(pady=2)

        for text, mode, row in modes:
            btn = tk.Button(row_frames[row], text=text, command=lambda m=mode: self.set_mode(m))
            btn.pack(side=tk.LEFT, padx=5)
            self.mode_buttons[mode] = btn

        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        self.dot_size_scale = tk.Scale(
            control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label='Dot Size',
            resolution=1, length=300, command=self.update_preview
        )
        self.dot_size_scale.set(INITIAL_MAX_DOT_SIZE)
        self.dot_size_scale.pack(side=tk.LEFT)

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

        resolution_frame = tk.Frame(self.root)
        resolution_frame.pack(pady=5)

        tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
        self.width_entry = tk.Entry(resolution_frame, textvariable=self.width_var, width=6)
        self.width_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
        self.height_entry = tk.Entry(resolution_frame, textvariable=self.height_var, width=6)
        self.height_entry.pack(side=tk.LEFT, padx=5)

        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)

        save_button = tk.Button(button_frame, text='Save PNG', command=self.save_image)
        save_button.pack(side=tk.LEFT, padx=5)
        regenerate_button = tk.Button(button_frame, text='Regenerate Pattern', command=self.update_preview)
        regenerate_button.pack(side=tk.LEFT, padx=5)

    def set_mode(self, mode):
        """Set the current pattern mode."""
        self.current_mode = mode
        self.update_mode_buttons()
        self.update_preview()

    def update_mode_buttons(self):
        """Update the visual state of mode buttons."""
        for mode, btn in self.mode_buttons.items():
            btn.config(relief=tk.SUNKEN if self.current_mode == mode else tk.RAISED)

    def on_canvas_resize(self, _event):
        """Handle canvas resize event."""
        self.update_preview()

    def update_output_dimensions(self, _event=None):
        """Update output dimensions based on paper size and DPI."""
        try:
            dpi = int(self.dpi_var.get())
            paper_width_inch = float(self.paper_width_var.get())
            paper_height_inch = float(self.paper_height_var.get())

            new_width = int(paper_width_inch * dpi)
            new_height = int(paper_height_inch * dpi)

            self.width_var.set(str(new_width))
            self.height_var.set(str(new_height))
        except ValueError:
            pass

    def get_settings(self):
        """Retrieve current settings from UI."""
        try:
            dot_size = self.dot_size_scale.get()
            dots_per_inch = int(self.density_var.get())
            dpi = int(self.dpi_var.get())
            return dot_size, dots_per_inch, dpi
        except ValueError:
            return INITIAL_MAX_DOT_SIZE, INITIAL_DENSITY, INITIAL_DPI

    def update_preview(self, _val=None):
        """Update the preview on the canvas."""
        self.preview_image = None

        drawer = CanvasDrawer(self.canvas)
        drawer.clear()

        dot_size, dots_per_inch, dpi = self.get_settings()

        preview_width = self.canvas.winfo_width()
        preview_height = self.canvas.winfo_height()

        if self.current_mode == 'static':
            self._generate_static_preview(preview_width, preview_height, dots_per_inch, dpi)
        else:
            self._generate_pattern(
                drawer, preview_width, preview_height, dot_size, dots_per_inch, dpi
            )

    def _generate_static_preview(self, width, height, dots_per_inch, dpi):
        """Generate static noise preview."""
        threshold = dots_per_inch / (dpi * dpi)
        # nosec B311
        binary = np.random.rand(height, width) < threshold
        static_img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
        self.preview_image = ImageTk.PhotoImage(static_img)
        self.canvas.create_image(0, 0, image=self.preview_image, anchor=tk.NW)

    def _generate_pattern(self, drawer, width, height, dot_size, dots_per_inch, dpi):
        # pylint: disable=too-many-arguments
        """Generate vector patterns using the drawer interface."""
        area_sq_inch = (width / dpi) * (height / dpi)
        num_dots = int(dots_per_inch * area_sq_inch)

        if self.current_mode == 'linear':
            linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    drawer.draw_oval(x, y, dot_size)

        elif self.current_mode == 'linear-square':
            linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
            spacing_px = max(1, int(dpi / linear_dpi))
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    drawer.draw_rectangle(x, y, dot_size)

        elif self.current_mode == 'random-square':
            for _ in range(num_dots):
                current_dot_size = random.randint(max(1, dot_size-2), dot_size) # nosec
                x = random.randint(current_dot_size, width - current_dot_size) # nosec
                y = random.randint(current_dot_size, height - current_dot_size) # nosec
                drawer.draw_rectangle(x, y, current_dot_size)

        elif self.current_mode == 'multi-size':
            self._generate_multi_size_pattern(drawer, width, height, dot_size, num_dots)

        else:  # 'random'
            for _ in range(num_dots):
                current_dot_size = random.randint(max(1, dot_size-2), dot_size) # nosec
                x = random.randint(current_dot_size, width - current_dot_size) # nosec
                y = random.randint(current_dot_size, height - current_dot_size) # nosec
                drawer.draw_oval(x, y, current_dot_size)

    def _generate_multi_size_pattern(self, drawer, width, height, base_dot_size, num_dots):
        """Helper to generate multi-size dot pattern."""
        dots_per_size = num_dots // 3
        remainder = num_dots % 3

        # Small dots
        small_size = max(1, int(base_dot_size * 0.7))
        medium_size = base_dot_size
        large_size = int(base_dot_size * 1.3)

        sizes = [
            (small_size, dots_per_size + (1 if remainder > 0 else 0)),
            (medium_size, dots_per_size + (1 if remainder > 1 else 0)),
            (large_size, dots_per_size)
        ]

        for size, count in sizes:
            for _ in range(count):
                x = random.randint(size, width - size) # nosec
                y = random.randint(size, height - size) # nosec
                drawer.draw_oval(x, y, size)

    def count_dots(self, img):
        """Count distinct connected components in the image."""
        arr = np.array(img.convert('L'))
        binary = arr < 128
        # pylint: disable=no-member
        _, num_labels = ndimage.label(binary)
        return num_labels

    def save_image(self):
        """Generate and save the image to a file."""
        try:
            dot_size, dots_per_inch, dpi = self.get_settings()
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            paper_width_inch = float(self.paper_width_var.get())
            paper_height_inch = float(self.paper_height_var.get())

            if any(v <= 0 for v in [width, height, paper_width_inch, paper_height_inch, dpi, dots_per_inch]):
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

        # Prepare for generation
        output_area_sq_inch = paper_width_inch * paper_height_inch

        # Scale dot size
        preview_width = self.canvas.winfo_width()
        preview_height = self.canvas.winfo_height()
        # Fallback if preview is not ready (e.g. running without GUI loop initially)
        if preview_width <= 1:
            preview_width, preview_height = DEFAULT_IMAGE_SIZE

        size_scale_factor = min(width / preview_width, height / preview_height)

        scaled_dot_size = max(1, int(dot_size * size_scale_factor))

        img = None
        placed_dots = 0

        if self.current_mode == 'static':
            threshold = dots_per_inch / (dpi * dpi)
            # nosec B311
            binary = np.random.rand(height, width) < threshold
            img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
            placed_dots = int(threshold * width * height)
        else:
            img = Image.new('RGB', (width, height), 'white')
            draw = ImageDraw.Draw(img)
            drawer = ImageDrawer(draw)

            self._generate_pattern(
                drawer, width, height, scaled_dot_size, dots_per_inch, dpi
            )

            if 'random' in self.current_mode or self.current_mode == 'multi-size':
                placed_dots = int(dots_per_inch * output_area_sq_inch)
            else:
                # Calculate for linear
                linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
                spacing_px = max(1, int(dpi / linear_dpi))
                cols = (width + spacing_px - 1) // spacing_px
                rows = (height + spacing_px - 1) // spacing_px
                placed_dots = cols * rows

        # Quantify dots
        actual_dot_count = self.count_dots(img)
        intended_density = placed_dots / output_area_sq_inch if output_area_sq_inch > 0 else 0
        actual_density = actual_dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0

        try:
            img.save(file_path, dpi=(dpi, dpi))
            messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\n"
                                f"Intended Dots: {placed_dots} ({intended_density:.2f} dots/sq inch)\n"
                                f"Actual Dots: {actual_dot_count} ({actual_density:.2f} dots/sq inch)\n"
                                f"Paper: {paper_width_inch}\" x {paper_height_inch}\"\n"
                                f"DPI: {dpi}")
        except Exception as e: # pylint: disable=broad-except
            messagebox.showerror("Save Error", f"Failed to save image: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SchlierenApp(root)
    root.mainloop()
