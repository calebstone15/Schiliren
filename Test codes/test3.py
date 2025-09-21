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
initial_density = 10  # Changed to match your usage (10 dots/sq inch)
initial_dpi = 300     # Initial DPI value
initial_printer_dpi = 300  # Initial printer DPI value
image_size = [960, 540]
output_width = 1920
output_height = 1080
current_mode = 'random'
preview_image = None

# Update preview
def update_preview(val=None):
    global preview_image
    canvas.delete('all')
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    dpi = dpi_scale.get()  # Get DPI from slider
    preview_width = canvas.winfo_width()
    preview_height = canvas.winfo_height()
    image_size[0] = preview_width
    image_size[1] = preview_height

    preview_area_sq_inch = (preview_width / dpi) * (preview_height / dpi)
    num_dots = int(dots_per_inch * preview_area_sq_inch)

    if current_mode == 'linear':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(dpi / linear_dpi))
        for x in range(0, preview_width, spacing_px):
            for y in range(0, preview_height, spacing_px):
                canvas.create_oval(x - dot_size, y - dot_size,
                                   x + dot_size, y + dot_size, fill='black')
    elif current_mode == 'linear-square':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(dpi / linear_dpi))
        for x in range(0, preview_width, spacing_px):
            for y in range(0, preview_height, spacing_px):
                half_size = dot_size
                canvas.create_rectangle(x - half_size, y - half_size,
                                      x + half_size, y + half_size, fill='black')
    elif current_mode == 'random-square':
        for _ in range(num_dots):
            x = random.randint(0, preview_width)
            y = random.randint(0, preview_height)
            current_dot_size = random.randint(max(1, dot_size-2), dot_size)
            half_size = current_dot_size
            canvas.create_rectangle(x - half_size, y - half_size,
                                  x + half_size, y + half_size, fill='black')
    elif current_mode == 'multi-size':
        # Dots with 3 different sizes (small, medium, large)
        small_size = max(1, dot_size - 2)
        medium_size = dot_size
        large_size = dot_size + 2
        
        # Distribute dots among three size categories
        dots_per_size = num_dots // 3
        
        # Small dots
        for _ in range(dots_per_size):
            x = random.randint(0, preview_width)
            y = random.randint(0, preview_height)
            canvas.create_oval(x - small_size, y - small_size,
                              x + small_size, y + small_size, fill='black')
        
        # Medium dots
        for _ in range(dots_per_size):
            x = random.randint(0, preview_width)
            y = random.randint(0, preview_height)
            canvas.create_oval(x - medium_size, y - medium_size,
                              x + medium_size, y + medium_size, fill='black')
        
        # Large dots
        for _ in range(dots_per_size):
            x = random.randint(0, preview_width)
            y = random.randint(0, preview_height)
            canvas.create_oval(x - large_size, y - large_size,
                              x + large_size, y + large_size, fill='black')
    elif current_mode == 'static':
        threshold = dots_per_inch / (dpi * dpi)  # Use slider DPI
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

    # Update output dimensions based on paper size and printer DPI
    update_output_dimensions()

# Function to update output dimensions based on paper size and printer DPI
def update_output_dimensions(event=None):
    try:
        printer_dpi = printer_dpi_scale.get()
        paper_width_inch = float(paper_width_entry.get())
        paper_height_inch = float(paper_height_entry.get())
        
        new_width = int(paper_width_inch * printer_dpi)
        new_height = int(paper_height_inch * printer_dpi)
        
        width_var.set(str(new_width))
        height_var.set(str(new_height))
    except ValueError:
        # Silently fail if we can't convert the values yet
        pass

# Count distinct black dots
def count_dots(img):
    arr = np.array(img.convert('L'))
    binary = arr < 128
    labels, num_labels = ndimage.label(binary)
    return num_labels

# Save image
def save_image():
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    dpi = dpi_scale.get()  # Get DPI from slider
    printer_dpi = printer_dpi_scale.get()  # Get printer DPI
    
    try:
        width = int(width_entry.get())
        height = int(height_entry.get())
        paper_width_inch = float(paper_width_entry.get())
        paper_height_inch = float(paper_height_entry.get())
        if width <= 0 or height <= 0 or paper_width_inch <= 0 or paper_height_inch <= 0:
            raise ValueError("Dimensions and paper size must be positive")
        # Warn if pixel dimensions don’t match paper size
        expected_width = paper_width_inch * dpi
        expected_height = paper_height_inch * dpi
        if abs(width - expected_width) > 1 or abs(height - expected_height) > 1:
            messagebox.showwarning("Resolution Mismatch", 
                f"Output resolution ({width}x{height}) does not match paper size "
                f"({paper_width_inch}\"x{paper_height_inch}\") at {dpi} DPI. "
                f"Expected {expected_width:.0f}x{expected_height:.0f} pixels.")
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
    draw = ImageDraw.Draw(img)
    output_area_sq_inch = paper_width_inch * paper_height_inch
    size_scale_factor = min(width / image_size[0], height / image_size[1])
    scaled_dot_size = max(1, int(dot_size * size_scale_factor))
    
    # Track placed dots
    placed_dots = 0
    if current_mode == 'linear':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(dpi / linear_dpi))
        for x in range(0, width, spacing_px):
            for y in range(0, height, spacing_px):
                draw.ellipse((x - scaled_dot_size, y - scaled_dot_size,
                              x + scaled_dot_size, y + scaled_dot_size), fill='black')
                placed_dots += 1
    elif current_mode == 'linear-square':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(dpi / linear_dpi))
        for x in range(0, width, spacing_px):
            for y in range(0, height, spacing_px):
                half_size = scaled_dot_size
                draw.rectangle((x - half_size, y - half_size,
                               x + half_size, y + half_size), fill='black')
                placed_dots += 1
    elif current_mode == 'random-square':
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = num_dots
        for _ in range(num_dots):
            x = random.randint(0, width)
            y = random.randint(0, height)
            current_dot_size = random.randint(max(1, scaled_dot_size-2), scaled_dot_size)
            half_size = current_dot_size
            draw.rectangle((x - half_size, y - half_size,
                           x + half_size, y + half_size), fill='black')
    elif current_mode == 'multi-size':
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = num_dots
        
        # Distribute dots among three size categories
        dots_per_size = num_dots // 3
        
        # Small dots
        small_size = max(1, int(scaled_dot_size * 0.7))
        for _ in range(dots_per_size):
            x = random.randint(0, width)
            y = random.randint(0, height)
            draw.ellipse((x - small_size, y - small_size,
                         x + small_size, y + small_size), fill='black')
        
        # Medium dots
        medium_size = scaled_dot_size
        for _ in range(dots_per_size):
            x = random.randint(0, width)
            y = random.randint(0, height)
            draw.ellipse((x - medium_size, y - medium_size,
                         x + medium_size, y + medium_size), fill='black')
        
        # Large dots
        large_size = int(scaled_dot_size * 1.3)
        for _ in range(dots_per_size):
            x = random.randint(0, width)
            y = random.randint(0, height)
            draw.ellipse((x - large_size, y - large_size,
                         x + large_size, y + large_size), fill='black')
    elif current_mode == 'static':
        threshold = dots_per_inch / (dpi * dpi)  # Use slider DPI
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = num_dots
        for _ in range(num_dots):
            x = random.randint(0, width)
            y = random.randint(0, height)
            draw.ellipse((x - scaled_dot_size, y - scaled_dot_size,
                          x + scaled_dot_size, y + scaled_dot_size), fill='black')
    else:  # 'random'
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = num_dots
        for _ in range(num_dots):
            x = random.randint(0, width)
            y = random.randint(0, height)
            current_dot_size = random.randint(max(1, scaled_dot_size-2), scaled_dot_size)
            draw.ellipse((x - current_dot_size, y - current_dot_size,
                          x + current_dot_size, y + current_dot_size), fill='black')
    
    # Quantify dots
    actual_dot_count = count_dots(img)
    intended_density = placed_dots / output_area_sq_inch if output_area_sq_inch > 0 else 0
    actual_density = actual_dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0
    
    try:
        img.save(file_path)
        messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\n"
                            f"Intended Dots: {placed_dots} ({intended_density:.2f} dots/sq inch)\n"
                            f"Actual Dots: {actual_dot_count} ({actual_density:.2f} dots/sq inch)\n"
                            f"Paper: {paper_width_inch}\" x {paper_height_inch}\"")
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save image: {e}")

# Mode switching functions
def set_mode_linear():
    global current_mode
    current_mode = 'linear'
    update_mode_buttons()
    update_preview()

def set_mode_linear_square():
    global current_mode
    current_mode = 'linear-square'
    update_mode_buttons()
    update_preview()

def set_mode_random():
    global current_mode
    current_mode = 'random'
    update_mode_buttons()
    update_preview()

def set_mode_random_square():
    global current_mode
    current_mode = 'random-square'
    update_mode_buttons()
    update_preview()

def set_mode_multi_size():
    global current_mode
    current_mode = 'multi-size'
    update_mode_buttons()
    update_preview()

def set_mode_static():
    global current_mode
    current_mode = 'static'
    update_mode_buttons()
    update_preview()

def update_mode_buttons():
    linear_button.config(relief=tk.SUNKEN if current_mode == 'linear' else tk.RAISED)
    linear_square_button.config(relief=tk.SUNKEN if current_mode == 'linear-square' else tk.RAISED)
    random_button.config(relief=tk.SUNKEN if current_mode == 'random' else tk.RAISED)
    random_square_button.config(relief=tk.SUNKEN if current_mode == 'random-square' else tk.RAISED)
    multi_size_button.config(relief=tk.SUNKEN if current_mode == 'multi-size' else tk.RAISED)
    static_button.config(relief=tk.SUNKEN if current_mode == 'static' else tk.RAISED)

# GUI setup
root = tk.Tk()
root.title("Schlieren Background Generator")

canvas = tk.Canvas(root, width=image_size[0], height=image_size[1], bg='white')
canvas.pack(fill=tk.BOTH, expand=True)

def on_canvas_resize(event):
    update_preview()
canvas.bind("<Configure>", on_canvas_resize)

mode_frame = tk.Frame(root)
mode_frame.pack(pady=5)

# First row of mode buttons
row1_frame = tk.Frame(mode_frame)
row1_frame.pack(pady=2)

linear_button = tk.Button(row1_frame, text='Linear Dots', command=set_mode_linear)
linear_button.pack(side=tk.LEFT, padx=5)
linear_square_button = tk.Button(row1_frame, text='Linear Squares', command=set_mode_linear_square)
linear_square_button.pack(side=tk.LEFT, padx=5)
random_button = tk.Button(row1_frame, text='Random Dots', command=set_mode_random)
random_button.pack(side=tk.LEFT, padx=5)

# Second row of mode buttons
row2_frame = tk.Frame(mode_frame)
row2_frame.pack(pady=2)

random_square_button = tk.Button(row2_frame, text='Random Squares', command=set_mode_random_square)
random_square_button.pack(side=tk.LEFT, padx=5)
multi_size_button = tk.Button(row2_frame, text='Multi-Size Dots', command=set_mode_multi_size)
multi_size_button.pack(side=tk.LEFT, padx=5)
static_button = tk.Button(row2_frame, text='Static Pattern', command=set_mode_static)
static_button.pack(side=tk.LEFT, padx=5)

control_frame = tk.Frame(root)
control_frame.pack(pady=5)

dot_size_scale = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label='Dot Size',
                          resolution=1, length=300, command=update_preview)
dot_size_scale.set(initial_max_dot_size)
dot_size_scale.pack(side=tk.LEFT)

# Add DPI slider to control_frame
dpi_scale = tk.Scale(control_frame, from_=72, to=1200, orient=tk.HORIZONTAL, 
                     label='DPI (Dots Per Inch)', resolution=1, length=300, command=update_preview)
dpi_scale.set(initial_dpi)
dpi_scale.pack(side=tk.LEFT)

# Increase the range of dots per inch slider to 300
spacing_scale = tk.Scale(control_frame, from_=1, to=300, orient=tk.HORIZONTAL, 
                        label='Target Density (dots/sq inch)', resolution=1, length=300, command=update_preview)
spacing_scale.set(initial_density)
spacing_scale.pack(side=tk.LEFT)

# Printer DPI slider
printer_dpi_frame = tk.Frame(root)
printer_dpi_frame.pack(pady=5)

printer_dpi_scale = tk.Scale(printer_dpi_frame, from_=72, to=1200, orient=tk.HORIZONTAL,
                     label='Printer DPI', resolution=1, length=300, command=update_output_dimensions)
printer_dpi_scale.set(initial_printer_dpi)
printer_dpi_scale.pack(side=tk.LEFT)

# Paper size frame
paper_frame = tk.Frame(root)
paper_frame.pack(pady=5)

tk.Label(paper_frame, text="Paper Width (in):").pack(side=tk.LEFT)
paper_width_var = tk.StringVar(value="6.4")
paper_width_entry = tk.Entry(paper_frame, textvariable=paper_width_var, width=6)
paper_width_entry.pack(side=tk.LEFT, padx=5)
paper_width_entry.bind("<KeyRelease>", update_output_dimensions)

tk.Label(paper_frame, text="Paper Height (in):").pack(side=tk.LEFT)
paper_height_var = tk.StringVar(value="3.6")
paper_height_entry = tk.Entry(paper_frame, textvariable=paper_height_var, width=6)
paper_height_entry.pack(side=tk.LEFT, padx=5)
paper_height_entry.bind("<KeyRelease>", update_output_dimensions)

# Create a frame for resolution settings
resolution_frame = tk.Frame(root)
resolution_frame.pack(pady=5)

tk.Label(resolution_frame, text="Output Width (px):").pack(side=tk.LEFT)
width_var = tk.StringVar(value=str(output_width))
width_entry = tk.Entry(resolution_frame, textvariable=width_var, width=6)
width_entry.pack(side=tk.LEFT, padx=5)

tk.Label(resolution_frame, text="Output Height (px):").pack(side=tk.LEFT)
height_var = tk.StringVar(value=str(output_height))
height_entry = tk.Entry(resolution_frame, textvariable=height_var, width=6)
height_entry.pack(side=tk.LEFT, padx=5)

# Button frame
button_frame = tk.Frame(root)
button_frame.pack(pady=5)

save_button = tk.Button(button_frame, text='Save PNG', command=save_image)
save_button.pack(side=tk.LEFT, padx=5)
regenerate_button = tk.Button(button_frame, text='Regenerate Pattern', command=update_preview)
regenerate_button.pack(side=tk.LEFT, padx=5)

# Initial calls
update_mode_buttons()
update_output_dimensions()  # Set initial output dimensions based on paper size
update_preview()

root.mainloop()