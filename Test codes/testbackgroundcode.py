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

# Function to update the preview on the canvas
def update_preview(val=None):  # val is unused but required for Scale command
    canvas.delete('all')
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    preview_width = canvas.winfo_width()
    preview_height = canvas.winfo_height()
    image_size[0] = preview_width
    image_size[1] = preview_height

    # For preview, scale density to assumed DPI (consistent with output)
    preview_width_inch = preview_width / DPI
    preview_height_inch = preview_height / DPI
    preview_area_sq_inch = preview_width_inch * preview_height_inch
    num_dots = int(dots_per_inch * preview_area_sq_inch)

    if current_mode == 'linear':
        # Linear pattern: fixed to use dots per sq inch (sqrt for linear spacing)
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(DPI / linear_dpi))
        for x in range(0, preview_width, spacing_px):
            for y in range(0, preview_height, spacing_px):
                canvas.create_oval(x - dot_size, y - dot_size,
                                   x + dot_size, y + dot_size, fill='black')
    elif current_mode == 'static':
        # Static pattern: density as percent black pixels (unchanged, but we'll quantify blobs later)
        threshold = dots_per_inch / 100
        static_img = Image.new('RGB', (preview_width, preview_height), 'white')
        pixels = static_img.load()
        for x in range(preview_width):
            for y in range(preview_height):
                if random.random() < threshold:
                    pixels[x, y] = (0, 0, 0)
        static_photo = ImageTk.PhotoImage(static_img)
        global preview_image
        preview_image = static_photo
        canvas.create_image(0, 0, image=preview_image, anchor=tk.NW)
    else:  # 'random'
        for _ in range(num_dots):
            x = random.randint(0, preview_width)
            y = random.randint(0, preview_height)
            current_dot_size = random.randint(max(1, dot_size-2), dot_size)
            canvas.create_oval(x - current_dot_size, y - current_dot_size,
                               x + current_dot_size, y + current_dot_size, fill='black')

# New function: Count distinct black dots (blobs) in a PIL Image
def count_dots(img):
    # Convert to grayscale numpy array
    arr = np.array(img.convert('L'))
    # Threshold to binary (black blobs: assume <128 is black, 255 white)
    binary = arr < 128
    # Label connected components (8-connectivity by default)
    labels, num_labels = ndimage.label(binary)
    # num_labels is the count of distinct blobs (dots)
    return num_labels

# Function to save the image as PNG
def save_image():
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    
    # Get output dimensions from entry fields
    try:
        width = int(width_entry.get())
        height = int(height_entry.get())
        if width <= 0 or height <= 0:
            raise ValueError("Dimensions must be positive")
    except ValueError as e:
        messagebox.showerror("Invalid Dimensions", f"Please enter valid dimensions: {e}")
        return
    
    # Open file dialog to get save location
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
        initialdir=os.path.expanduser("~"),
        title="Save Schlieren Background"
    )
    
    if not file_path:  # User cancelled
        return
    
    # Create image with specified dimensions
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Calculate output area in square inches (at assumed DPI)
    output_area_sq_inch = (width / DPI) * (height / DPI)
    size_scale_factor = min(width / image_size[0], height / image_size[1])
    scaled_dot_size = max(1, int(dot_size * size_scale_factor))

    if current_mode == 'linear':
        # Fixed: use sqrt for true dots per sq inch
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
    
    # New: Quantify dots before saving
    dot_count = count_dots(img)
    density = dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0
    
    try:
        img.save(file_path)
        messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\nTotal Dots: {dot_count}\nDensity: {density:.2f} dots/sq inch (at {DPI} DPI)")
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save image: {e}")

# Mode switching functions (unchanged)
def set_mode_linear():
    global current_mode
    current_mode = 'linear'
    spacing_scale.set(10)  # Lower density for linear pattern by default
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
    # Update button appearance based on current mode
    linear_button.config(relief=tk.SUNKEN if current_mode == 'linear' else tk.RAISED)
    random_button.config(relief=tk.SUNKEN if current_mode == 'random' else tk.RAISED)
    static_button.config(relief=tk.SUNKEN if current_mode == 'static' else tk.RAISED)

# Create the main window (unchanged)
root = tk.Tk()
root.title("Schlieren Background Generator")

# Create a canvas for preview (make it expandable)
canvas = tk.Canvas(root, width=image_size[0], height=image_size[1], bg='white')
canvas.pack(fill=tk.BOTH, expand=True)

# Bind canvas resize event to update preview
def on_canvas_resize(event):
    update_preview()

canvas.bind("<Configure>", on_canvas_resize)

# Create a frame for mode selection
mode_frame = tk.Frame(root)
mode_frame.pack(pady=5)

# Mode selection buttons
linear_button = tk.Button(mode_frame, text='Linear Pattern', command=set_mode_linear)
linear_button.pack(side=tk.LEFT, padx=5)

random_button = tk.Button(mode_frame, text='Random Pattern', command=set_mode_random)
random_button.pack(side=tk.LEFT, padx=5)

static_button = tk.Button(mode_frame, text='Static Pattern', command=set_mode_static)
static_button.pack(side=tk.LEFT, padx=5)

# Create a frame for controls
control_frame = tk.Frame(root)
control_frame.pack(pady=5)

# Slider for dot size
dot_size_scale = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label='Dot Size',
                          resolution=1, length=300, command=update_preview)
dot_size_scale.set(initial_max_dot_size)
dot_size_scale.pack(side=tk.LEFT)

# Slider for spacing/density
spacing_scale = tk.Scale(control_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                         label='Density (dots per sq. inch)',
                         resolution=1, length=300, command=update_preview)
spacing_scale.set(initial_density)
spacing_scale.pack(side=tk.LEFT)

# Create a frame for resolution settings
resolution_frame = tk.Frame(root)
resolution_frame.pack(pady=5)

# Width input
tk.Label(resolution_frame, text="Output Width:").pack(side=tk.LEFT)
width_var = tk.StringVar(value=str(output_width))  # Default 1920
width_entry = tk.Entry(resolution_frame, textvariable=width_var, width=6)
width_entry.pack(side=tk.LEFT, padx=5)

# Height input
tk.Label(resolution_frame, text="Output Height:").pack(side=tk.LEFT)
height_var = tk.StringVar(value=str(output_height))  # Default 1080
height_entry = tk.Entry(resolution_frame, textvariable=height_var, width=6)
height_entry.pack(side=tk.LEFT, padx=5)

# Button frame
button_frame = tk.Frame(root)
button_frame.pack(pady=5)

# Button to save the image
save_button = tk.Button(button_frame, text='Save PNG', command=save_image)
save_button.pack(side=tk.LEFT, padx=5)

# Add a regenerate button to create a new random pattern
regenerate_button = tk.Button(button_frame, text='Regenerate Pattern', command=update_preview)
regenerate_button.pack(side=tk.LEFT, padx=5)

# Set initial mode button states
update_mode_buttons()

# Initial preview update
update_preview()

# Start the GUI loop
root.mainloop()