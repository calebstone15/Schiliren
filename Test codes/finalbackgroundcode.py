import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk
import random
import os
import numpy as np
import math
import scipy.ndimage as ndimage  # Requires: pip install scipy

# Initial parameters
initial_max_dot_size = 5
initial_density = 50
image_size = [960, 540]  # Mutable list for canvas resizing
output_width = 1920
output_height = 1080
DPI = 300  # Consistent DPI for all calculations
current_mode = 'random'  # Visualization mode: 'random', 'linear', 'static'

# Ensure preview_image is global to prevent garbage collection
preview_image = None

# Function to update the preview on the canvas
def update_preview(val=None):  # val unused but required for Scale
    global preview_image
    canvas.delete('all')
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    preview_width = canvas.winfo_width()
    preview_height = canvas.winfo_height()
    image_size[0] = preview_width
    image_size[1] = preview_height

    # Scale density to preview area (in inches at DPI)
    preview_area_sq_inch = (preview_width / DPI) * (preview_height / DPI)
    num_dots = int(dots_per_inch * preview_area_sq_inch)

    if current_mode == 'linear':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(DPI / linear_dpi))
        for x in range(0, preview_width, spacing_px):
            for y in range(0, preview_height, spacing_px):
                canvas.create_oval(x - dot_size, y - dot_size,
                                   x + dot_size, y + dot_size, fill='black')
    elif current_mode == 'static':
        threshold = dots_per_inch / 100
        static_img = Image.new('RGB', (preview_width, preview_height), 'white')
        pixels = static_img.load()
        for x in range(preview_width):
            for y in range(preview_height):
                if random.random() < threshold:
                    pixels[x, y] = (0, 0, 0)
        preview_image = ImageTk.PhotoImage(static_img)
        canvas.create_image(0, 0, image=preview_image, anchor=tk.NW)
    else:  # 'random'
        for _ in range(num_dots):
            x = random.randint(0, preview_width)
            y = random.randint(0, preview_height)
            current_dot_size = random.randint(max(1, dot_size-2), dot_size)
            canvas.create_oval(x - current_dot_size, y - current_dot_size,
                               x + current_dot_size, y + current_dot_size, fill='black')

# Function to count distinct black dots (blobs)
def count_dots(img):
    arr = np.array(img.convert('L'))
    binary = arr < 128  # Black pixels < 128, white = 255
    labels, num_labels = ndimage.label(binary)
    return num_labels

# Function to save the image as PNG
def save_image():
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    
    # Get pixel dimensions and paper size
    try:
        width = int(width_entry.get())
        height = int(height_entry.get())
        paper_width_inch = float(paper_width_entry.get())
        paper_height_inch = float(paper_height_entry.get())
        if width <= 0 or height <= 0 or paper_width_inch <= 0 or paper_height_inch <= 0:
            raise ValueError("Dimensions and paper size must be positive")
    except ValueError as e:
        messagebox.showerror("Invalid Input", f"Please enter valid numbers: {e}")
        return
    
    # Open file dialog
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
        initialdir=os.path.expanduser("~"),
        title="Save Schlieren Background"
    )
    
    if not file_path:
        return
    
    # Create image
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Use paper size for density calculation
    output_area_sq_inch = paper_width_inch * paper_height_inch
    size_scale_factor = min(width / image_size[0], height / image_size[1])
    scaled_dot_size = max(1, int(dot_size * size_scale_factor))

    if current_mode == 'linear':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(DPI / linear_dpi))
        for x in range(0, width, spacing_px):
            for y in range(0, height, spacing_px):
                draw.ellipse((x - scaled_dot_size, y - scaled_dot_size,
                              x + scaled_dot_size, y + scaled_dot_size), fill='black')
    elif current_mode == 'static':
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
    
    # Quantify dots
    dot_count = count_dots(img)
    density = dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0
    
    try:
        img.save(file_path)
        messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\nTotal Dots: {dot_count}\nDensity: {density:.2f} dots/sq inch\n(Paper: {paper_width_inch}\" x {paper_height_inch}\")")
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save image: {e}")

# Mode switching functions
def set_mode_linear():
    global current_mode
    current_mode = 'linear'
    spacing_scale.set(10)
    update_mode_buttons()
    update_preview()

def set_mode_random():
    global current_mode
    current_mode = 'random'
    update_mode_buttons()
    update_preview()

def set_mode_static():
    global current_mode
    current_mode = 'static'
    update_mode_buttons()
    update_preview()

def update_mode_buttons():
    linear_button.config(relief=tk.SUNKEN if current_mode == 'linear' else tk.RAISED)
    random_button.config(relief=tk.SUNKEN if current_mode == 'random' else tk.RAISED)
    static_button.config(relief=tk.SUNKEN if current_mode == 'static' else tk.RAISED)

# Create main window
root = tk.Tk()
root.title("Schlieren Background Generator")

# Create canvas
canvas = tk.Canvas(root, width=image_size[0], height=image_size[1], bg='white')
canvas.pack(fill=tk.BOTH, expand=True)

# Bind canvas resize
def on_canvas_resize(event):
    update_preview()
canvas.bind("<Configure>", on_canvas_resize)

# Mode selection frame
mode_frame = tk.Frame(root)
mode_frame.pack(pady=5)

# Mode buttons
linear_button = tk.Button(mode_frame, text='Linear Pattern', command=set_mode_linear)
linear_button.pack(side=tk.LEFT, padx=5)
random_button = tk.Button(mode_frame, text='Random Pattern', command=set_mode_random)
random_button.pack(side=tk.LEFT, padx=5)
static_button = tk.Button(mode_frame, text='Static Pattern', command=set_mode_static)
static_button.pack(side=tk.LEFT, padx=5)

# Control frame for sliders
control_frame = tk.Frame(root)
control_frame.pack(pady=5)

# Sliders
dot_size_scale = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label='Dot Size',
                          resolution=1, length=300, command=update_preview)
dot_size_scale.set(initial_max_dot_size)
dot_size_scale.pack(side=tk.LEFT)

spacing_scale = tk.Scale(control_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                         label='Density (dots per sq. inch)',
                         resolution=1, length=300, command=update_preview)
spacing_scale.set(initial_density)
spacing_scale.pack(side=tk.LEFT)

# Resolution frame
resolution_frame = tk.Frame(root)
resolution_frame.pack(pady=5)

# Pixel width input
tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
width_var = tk.StringVar(value=str(output_width))
width_entry = tk.Entry(resolution_frame, textvariable=width_var, width=6)
width_entry.pack(side=tk.LEFT, padx=5)

# Pixel height input
tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
height_var = tk.StringVar(value=str(output_height))
height_entry = tk.Entry(resolution_frame, textvariable=height_var, width=6)
height_entry.pack(side=tk.LEFT, padx=5)

# Paper width input (new)
tk.Label(resolution_frame, text="Paper Width (in):").pack(side=tk.LEFT)
paper_width_var = tk.StringVar(value="6.4")  # Default: 1920/300
paper_width_entry = tk.Entry(resolution_frame, textvariable=paper_width_var, width=6)
paper_width_entry.pack(side=tk.LEFT, padx=5)

# Paper height input (new)
tk.Label(resolution_frame, text="Paper Height (in):").pack(side=tk.LEFT)
paper_height_var = tk.StringVar(value="3.6")  # Default: 1080/300
paper_height_entry = tk.Entry(resolution_frame, textvariable=paper_height_var, width=6)
paper_height_entry.pack(side=tk.LEFT, padx=5)

# Button frame
button_frame = tk.Frame(root)
button_frame.pack(pady=5)

# Save and regenerate buttons
save_button = tk.Button(button_frame, text='Save PNG', command=save_image)
save_button.pack(side=tk.LEFT, padx=5)
regenerate_button = tk.Button(button_frame, text='Regenerate Pattern', command=update_preview)
regenerate_button.pack(side=tk.LEFT, padx=5)

# Initialize mode buttons
update_mode_buttons()

# Initial preview
update_preview()

# Start GUI
root.mainloop()