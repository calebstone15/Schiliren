import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk
import random
import os
import numpy as np
import math
import scipy.ndimage as ndimage

def _draw_linear(draw, width, height, dots_per_inch, dpi, scaled_dot_size):
    placed_dots = 0
    linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
    spacing_px = max(1, int(dpi / linear_dpi))
    for x in range(0, width, spacing_px):
        for y in range(0, height, spacing_px):
            draw.ellipse((x - scaled_dot_size, y - scaled_dot_size,
                          x + scaled_dot_size, y + scaled_dot_size), fill='black')
            placed_dots += 1
    return placed_dots

def _draw_linear_square(draw, width, height, dots_per_inch, dpi, scaled_dot_size):
    placed_dots = 0
    linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
    spacing_px = max(1, int(dpi / linear_dpi))
    for x in range(0, width, spacing_px):
        for y in range(0, height, spacing_px):
            half_size = scaled_dot_size
            draw.rectangle((x - half_size, y - half_size,
                           x + half_size, y + half_size), fill='black')
            placed_dots += 1
    return placed_dots

def _draw_random_square(draw, width, height, num_dots, scaled_dot_size):
    for _ in range(num_dots):
        current_dot_size = random.randint(max(1, scaled_dot_size-2), scaled_dot_size)
        half_size = current_dot_size
        x = random.randint(half_size, width - half_size)
        y = random.randint(half_size, height - half_size)
        draw.rectangle((x - half_size, y - half_size,
                       x + half_size, y + half_size), fill='black')
    return num_dots

def _draw_multi_size(draw, width, height, num_dots, scaled_dot_size):
    # Distribute dots among three size categories, handling remainder
    dots_per_size = num_dots // 3
    remainder = num_dots % 3

    # Small dots
    small_size = max(1, int(scaled_dot_size * 0.7))
    for _ in range(dots_per_size + (1 if remainder > 0 else 0)):
        x = random.randint(small_size, width - small_size)
        y = random.randint(small_size, height - small_size)
        draw.ellipse((x - small_size, y - small_size,
                     x + small_size, y + small_size), fill='black')

    # Medium dots
    medium_size = scaled_dot_size
    for _ in range(dots_per_size + (1 if remainder > 1 else 0)):
        x = random.randint(medium_size, width - medium_size)
        y = random.randint(medium_size, height - medium_size)
        draw.ellipse((x - medium_size, y - medium_size,
                     x + medium_size, y + medium_size), fill='black')

    # Large dots
    large_size = int(scaled_dot_size * 1.3)
    for _ in range(dots_per_size):
        x = random.randint(large_size, width - large_size)
        y = random.randint(large_size, height - large_size)
        draw.ellipse((x - large_size, y - large_size,
                     x + large_size, y + large_size), fill='black')
    return num_dots

def _draw_static(width, height, dots_per_inch, dpi):
    threshold = dots_per_inch / (dpi * dpi)  # Use dpi for output resolution
    # Vectorized generation for performance
    binary = np.random.rand(height, width) < threshold
    img = Image.fromarray(255 * (1 - binary.astype(np.uint8)), 'L').convert('RGB')
    placed_dots = int(threshold * width * height)
    return img, placed_dots

def _draw_random(draw, width, height, num_dots, scaled_dot_size):
    for _ in range(num_dots):
        current_dot_size = random.randint(max(1, scaled_dot_size-2), scaled_dot_size)
        x = random.randint(current_dot_size, width - current_dot_size)
        y = random.randint(current_dot_size, height - current_dot_size)
        draw.ellipse((x - current_dot_size, y - current_dot_size,
                      x + current_dot_size, y + current_dot_size), fill='black')
    return num_dots

def save_image_refactored(dot_size_scale, density_entry, dpi_entry, width_entry, height_entry,
                          paper_width_entry, paper_height_entry, current_mode, image_size, count_dots_func):
    dot_size = dot_size_scale.get()

    # Get values from entry fields
    try:
        dots_per_inch = int(density_entry.get())
        dpi = int(dpi_entry.get())
        width = int(width_entry.get())
        height = int(height_entry.get())
        paper_width_inch = float(paper_width_entry.get())
        paper_height_inch = float(paper_height_entry.get())

        if width <= 0 or height <= 0 or paper_width_inch <= 0 or paper_height_inch <= 0 or dpi <= 0 or dots_per_inch <= 0:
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

    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    output_area_sq_inch = paper_width_inch * paper_height_inch
    size_scale_factor = min(width / image_size[0], height / image_size[1])
    scaled_dot_size = max(1, int(dot_size * size_scale_factor))

    placed_dots = 0

    if current_mode == 'linear':
        placed_dots = _draw_linear(draw, width, height, dots_per_inch, dpi, scaled_dot_size)
    elif current_mode == 'linear-square':
        placed_dots = _draw_linear_square(draw, width, height, dots_per_inch, dpi, scaled_dot_size)
    elif current_mode == 'random-square':
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = _draw_random_square(draw, width, height, num_dots, scaled_dot_size)
    elif current_mode == 'multi-size':
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = _draw_multi_size(draw, width, height, num_dots, scaled_dot_size)
    elif current_mode == 'static':
        img, placed_dots = _draw_static(width, height, dots_per_inch, dpi)
        # Re-assigning img, so draw object is invalidated if we were using it, but _draw_static returns new img
    else:  # 'random'
        num_dots = int(dots_per_inch * output_area_sq_inch)
        placed_dots = _draw_random(draw, width, height, num_dots, scaled_dot_size)

    # Quantify dots
    actual_dot_count = count_dots_func(img)
    intended_density = placed_dots / output_area_sq_inch if output_area_sq_inch > 0 else 0
    actual_density = actual_dot_count / output_area_sq_inch if output_area_sq_inch > 0 else 0

    try:
        # Save with DPI information embedded in the image metadata
        img.save(file_path, dpi=(dpi, dpi))
        messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\n"
                            f"Intended Dots: {placed_dots} ({intended_density:.2f} dots/sq inch)\n"
                            f"Actual Dots: {actual_dot_count} ({actual_density:.2f} dots/sq inch)\n"
                            f"Paper: {paper_width_inch}\" x {paper_height_inch}\"\n"
                            f"DPI: {dpi}")
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save image: {e}")
