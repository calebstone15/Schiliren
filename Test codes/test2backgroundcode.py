# ... (previous imports and unchanged code remain the same)

# Add configurable DPI (still defaults to 300)
DPI = 300

# ... (other initial parameters unchanged)

# Function to save the image as PNG
def save_image():
    dot_size = dot_size_scale.get()
    dots_per_inch = spacing_scale.get()
    
    # Get output dimensions from entry fields (now in physical inches)
    try:
        paper_width_inch = float(paper_width_entry.get())  # New: physical width in inches
        paper_height_inch = float(paper_height_entry.get())  # New: physical height in inches
        dpi = float(dpi_entry.get()) if dpi_entry.get() else DPI  # New: user-specified DPI, fallback to default
        if paper_width_inch <= 0 or paper_height_inch <= 0 or dpi <= 0:
            raise ValueError("Dimensions and DPI must be positive")
        width = int(paper_width_inch * dpi)  # Convert to pixels
        height = int(paper_height_inch * dpi)
    except ValueError as e:
        messagebox.showerror("Invalid Input", f"Please enter valid paper dimensions and DPI: {e}")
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
    
    # Create image with specified pixel dimensions
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Use paper size directly for area (in square inches)
    output_area_sq_inch = paper_width_inch * paper_height_inch
    size_scale_factor = min(width / image_size[0], height / image_size[1])
    scaled_dot_size = max(1, int(dot_size * size_scale_factor))

    if current_mode == 'linear':
        linear_dpi = math.sqrt(dots_per_inch) if dots_per_inch > 0 else 1
        spacing_px = max(1, int(dpi / linear_dpi))  # Use user DPI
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
        messagebox.showinfo("Success", f"Image saved to:\n{file_path}\n\nTotal Dots: {dot_count}\nDensity: {density:.2f} dots/sq inch (at {dpi:.1f} DPI)")
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save image: {e}")

# ... (mode functions, canvas setup, etc., unchanged)

# Modified resolution frame to use paper size
resolution_frame = tk.Frame(root)
resolution_frame.pack(pady=5)

# Paper width input (in inches)
tk.Label(resolution_frame, text="Paper Width (in):").pack(side=tk.LEFT)
paper_width_var = tk.StringVar(value="6.4")  # Default: matches 1920/300
paper_width_entry = tk.Entry(resolution_frame, textvariable=paper_width_var, width=6)
paper_width_entry.pack(side=tk.LEFT, padx=5)

# Paper height input (in inches)
tk.Label(resolution_frame, text="Paper Height (in):").pack(side=tk.LEFT)
paper_height_var = tk.StringVar(value="3.6")  # Default: matches 1080/300
paper_height_entry = tk.Entry(resolution_frame, textvariable=paper_height_var, width=6)
paper_height_entry.pack(side=tk.LEFT, padx=5)

# DPI input
tk.Label(resolution_frame, text="DPI:").pack(side=tk.LEFT)
dpi_var = tk.StringVar(value=str(DPI))  # Default 300
dpi_entry = tk.Entry(resolution_frame, textvariable=dpi_var, width=6)
dpi_entry.pack(side=tk.LEFT, padx=5)

# ... (rest of GUI setup unchanged: button_frame, save_button, etc.)

# ... (mainloop and other unchanged code)