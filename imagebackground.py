import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk
import random
import os
import numpy as np
import math  # Added for sqrt in linear mode fix
import scipy.ndimage as ndimage  # Added for blob counting; pip install scipy if needed

# Initial parameters
initial_max_dot_size = 5
initial_density = 50
image_size = [960, 540]  # Use a mutable list for dynamic resizing
output_width = 1920
output_height = 1080

# Visualization mode - 'random' (default), 'linear', 'static'
current_mode = 'random'

# Assumed DPI for all density calculations (consistent across preview and output)
DPI = 300

def calculate_linear_spacing(dots_per_inch, dpi):
    """
    Calculates the spacing in pixels for a linear grid based on dots per square inch.
    """
    linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
    spacing_px = max(1, int(dpi / linear_dpi))
    return spacing_px

class SchlierenApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Schlieren Background Generator")

        # Parameters
        self.max_dot_size = initial_max_dot_size
        self.density = initial_density
        self.image_size = image_size
        self.current_mode = current_mode
        self.preview_image = None

        # Create UI
        self.create_widgets()

        # Initial updates
        self.update_mode_buttons()
        self.update_preview()

    def create_widgets(self):
        # Preview canvas
        self.canvas = tk.Canvas(self.root, width=self.image_size[0], height=self.image_size[1], bg='white')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

        # Mode selection
        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=5)

        self.linear_button = tk.Button(mode_frame, text='Linear Pattern', command=self.set_mode_linear)
        self.linear_button.pack(side=tk.LEFT, padx=5)

        self.random_button = tk.Button(mode_frame, text='Random Pattern', command=self.set_mode_random)
        self.random_button.pack(side=tk.LEFT, padx=5)

        self.static_button = tk.Button(mode_frame, text='Static Pattern', command=self.set_mode_static)
        self.static_button.pack(side=tk.LEFT, padx=5)

        # Controls
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        self.dot_size_scale = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label='Dot Size',
                                       resolution=1, length=300, command=self.update_preview)
        self.dot_size_scale.set(self.max_dot_size)
        self.dot_size_scale.pack(side=tk.LEFT)

        self.spacing_scale = tk.Scale(control_frame, from_=1, to=100, orient=tk.HORIZONTAL,
                                      label='Density (dots per sq. inch)',
                                      resolution=1, length=300, command=self.update_preview)
        self.spacing_scale.set(self.density)
        self.spacing_scale.pack(side=tk.LEFT)

        # Resolution
        resolution_frame = tk.Frame(self.root)
        resolution_frame.pack(pady=5)

        tk.Label(resolution_frame, text="Output Width:").pack(side=tk.LEFT)
        self.width_var = tk.StringVar(value=str(output_width))
        self.width_entry = tk.Entry(resolution_frame, textvariable=self.width_var, width=6)
        self.width_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(resolution_frame, text="Output Height:").pack(side=tk.LEFT)
        self.height_var = tk.StringVar(value=str(output_height))
        self.height_entry = tk.Entry(resolution_frame, textvariable=self.height_var, width=6)
        self.height_entry.pack(side=tk.LEFT, padx=5)

        # Buttons
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)

        save_button = tk.Button(button_frame, text='Save PNG', command=self.save_image)
        save_button.pack(side=tk.LEFT, padx=5)

        regenerate_button = tk.Button(button_frame, text='Regenerate Pattern', command=self.update_preview)
        regenerate_button.pack(side=tk.LEFT, padx=5)

    def on_canvas_resize(self, event):
        self.update_preview()

    def set_mode_linear(self):
        self.current_mode = 'linear'
        self.spacing_scale.set(10)  # Lower density for linear pattern by default
        self.update_mode_buttons()
        self.update_preview()

    def set_mode_random(self):
        self.current_mode = 'random'
        self.update_mode_buttons()
        self.update_preview()

    def set_mode_static(self):
        self.current_mode = 'static'
        self.update_mode_buttons()
        self.update_preview()

    def update_mode_buttons(self):
        self.linear_button.config(relief=tk.SUNKEN if self.current_mode == 'linear' else tk.RAISED)
        self.random_button.config(relief=tk.SUNKEN if self.current_mode == 'random' else tk.RAISED)
        self.static_button.config(relief=tk.SUNKEN if self.current_mode == 'static' else tk.RAISED)

    def update_preview(self, val=None):
        self.canvas.delete('all')
        dot_size = self.dot_size_scale.get()
        dots_per_inch = self.spacing_scale.get()
        preview_width = self.canvas.winfo_width()
        preview_height = self.canvas.winfo_height()

        # If canvas is not yet drawn
        if preview_width == 1:
            preview_width = self.image_size[0]
            preview_height = self.image_size[1]
        else:
            self.image_size[0] = preview_width
            self.image_size[1] = preview_height

        preview_width_inch = preview_width / DPI
        preview_height_inch = preview_height / DPI
        preview_area_sq_inch = preview_width_inch * preview_height_inch
        num_dots = int(dots_per_inch * preview_area_sq_inch)

        if self.current_mode == 'linear':
            # Linear pattern: fixed to use dots per sq inch (sqrt for linear spacing)
            spacing_px = calculate_linear_spacing(dots_per_inch, DPI)
            for x in range(0, preview_width, spacing_px):
                for y in range(0, preview_height, spacing_px):
                    self.canvas.create_oval(x - dot_size, y - dot_size,
                                            x + dot_size, y + dot_size, fill='black')
        elif self.current_mode == 'static':
            threshold = dots_per_inch / 100
            static_img = Image.new('RGB', (preview_width, preview_height), 'white')
            pixels = static_img.load()
            for x in range(preview_width):
                for y in range(preview_height):
                    if random.random() < threshold:
                        pixels[x, y] = (0, 0, 0)
            static_photo = ImageTk.PhotoImage(static_img)
            self.preview_image = static_photo  # Keep reference
            self.canvas.create_image(0, 0, image=self.preview_image, anchor=tk.NW)
        else:  # 'random'
            for _ in range(num_dots):
                x = random.randint(0, preview_width)
                y = random.randint(0, preview_height)
                current_dot_size = random.randint(max(1, dot_size-2), dot_size)
                self.canvas.create_oval(x - current_dot_size, y - current_dot_size,
                                        x + current_dot_size, y + current_dot_size, fill='black')

    def save_image(self):
        dot_size = self.dot_size_scale.get()
        dots_per_inch = self.spacing_scale.get()

        try:
            width = int(self.width_entry.get())
            height = int(self.height_entry.get())
            if width <= 0 or height <= 0:
                raise ValueError("Dimensions must be positive")
        except ValueError as e:
            messagebox.showerror("Invalid Dimensions", f"Please enter valid dimensions: {e}")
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
        draw = ImageDraw.Draw(img)

        output_area_sq_inch = (width / DPI) * (height / DPI)
        size_scale_factor = min(width / self.image_size[0], height / self.image_size[1])
        scaled_dot_size = max(1, int(dot_size * size_scale_factor))

        if self.current_mode == 'linear':
            # Fixed: use sqrt for true dots per sq inch
            spacing_px = calculate_linear_spacing(dots_per_inch, DPI)
            for x in range(0, width, spacing_px):
                for y in range(0, height, spacing_px):
                    draw.ellipse((x - scaled_dot_size, y - scaled_dot_size,
                                  x + scaled_dot_size, y + scaled_dot_size), fill='black')
        elif self.current_mode == 'static':
            threshold = dots_per_inch / 100
            pixels = img.load()
            for x in range(width):
                for y in range(height):
                    if random.random() < threshold:
                        pixels[x, y] = (0, 0, 0)
        else:  # 'random'
            num_dots = int(dots_per_inch * output_area_sq_inch)
            for _ in range(num_dots):
                x = random.randint(0, width)
                y = random.randint(0, height)
                current_dot_size = random.randint(max(1, scaled_dot_size-2), scaled_dot_size)
                draw.ellipse((x - current_dot_size, y - current_dot_size,
                              x + current_dot_size, y + current_dot_size), fill='black')

        dot_count = count_dots(img)
        density = dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0

        try:
            img.save(file_path)
            messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\nTotal Dots: {dot_count}\nDensity: {density:.2f} dots/sq inch (at {DPI} DPI)")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save image: {e}")

def count_dots(img):
    # Convert to grayscale numpy array
    arr = np.array(img.convert('L'))
    # Threshold to binary (black blobs: assume <128 is black, 255 white)
    binary = arr < 128
    # Label connected components (8-connectivity by default)
    labels, num_labels = ndimage.label(binary)
    # num_labels is the count of distinct blobs (dots)
    return num_labels

if __name__ == "__main__":
    root = tk.Tk()
    app = SchlierenApp(root)
    root.mainloop()
