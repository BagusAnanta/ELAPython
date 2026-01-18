import os
import tkinter as tk
from tkinter import filedialog, ttk
from PIL import Image, ImageTk, ImageChops, ImageEnhance, ImageDraw
import numpy as np
from PIL.ExifTags import TAGS
from pdf2image import convert_from_path

class ELA_APP:
    
    def __init__(self, root):
        self.root = root
        self.root.title("Error Level Analysis (ELA) Tool")
        self.root.geometry("1300x700")
        self.root.configure(bg="#f0f0f0")

        self.tab_control = ttk.Notebook(self.root)
        self.ela_tab = tk.Frame(self.tab_control, bg="white")
        self.meta_tab = tk.Frame(self.tab_control, bg="white")

        self.tab_control.add(self.ela_tab, text="ELA Analysis")
        self.tab_control.add(self.meta_tab, text="Metadata Viewer")
        self.tab_control.pack(expand=1, fill="both")

        self.create_ela_tab()
        self.create_meta_tab()

    def create_ela_tab(self):
        self.ela_image = None
        self.highlighted_ela_image = None
        # corrected: use `highlighted_ela_image` only
        self.original_image = None
        self.zoom_level = 1.0
        self.zoom_step = 0.2

        self.load_button = tk.Button(self.ela_tab, text="Load Image", command=self.load_image, bg="#4caf50", fg="white").pack(pady=10)

        self.zoom_frame = tk.Frame(self.ela_tab, bg="#f8f8f8")
        self.zoom_frame.pack(pady=5)

        tk.Button(self.zoom_frame, text="Zoom In", command=self.zoom_in, bg="#2196f3", fg="white").grid(row=0, column=0, padx=5)
        tk.Button(self.zoom_frame, text="Zoom Out", command=self.zoom_out, bg="#2196f3", fg="white").grid(row=0, column=1, padx=5)
        tk.Button(self.zoom_frame, text="Highlight Forgery", command=self.highlight_forgery, bg="#2196f3", fg="white").grid(row=0, column=2, padx=5)

        self.canvas = tk.Canvas(self.ela_tab, bg="#e0e0e0")
        self.scroll_x = tk.Scrollbar(self.ela_tab, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.scroll_y = tk.Scrollbar(self.ela_tab, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.scroll_x.set, yscrollcommand=self.scroll_y.set)

        self.scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.image_frame = tk.Frame(self.canvas, bg="#f0f0f0")
        self.canvas.create_window((0, 0), window=self.image_frame, anchor="nw")

        self.original_panel = tk.Label(self.image_frame, text="Original Image", bg="#f0f0f0", font=("Arial", 14))
        self.original_panel.grid(row=0, column=0, padx=20)

        self.overlay_panel = tk.Label(self.image_frame, text="Forgery Highlight", bg="#f0f0f0", font=("Arial", 14))
        self.overlay_panel.grid(row=0, column=1, padx=20)

        self.ela_panel = tk.Label(self.image_frame, text="ELA Image with Highlight", bg="#f0f0f0", font=("Arial", 14))
        self.ela_panel.grid(row=0, column=2, padx=20)

        self.image_frame.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

    def create_meta_tab(self):
        self.meta_text = tk.Text(self.meta_tab, wrap=tk.WORD, bg="#f8f8f8", font=("Arial", 12), fg="#333333")
        self.meta_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    def load_image(self):
        # after opeen file dialog, I can't select any file in here 
        # how to fix it?
        # ensure patterns are provided as a tuple/list so GTK/Tk shows files
        # corrected: added filetypes parameter as a list of tuples
        file_path = filedialog.askopenfilename(initialdir = "/",
                                               filetypes=[("Image Files", ("*.jpg", "*.jpeg", "*.png", "*.pdf")), ("All files", "*")])
        if not file_path:
            return
        
        # checjk if the file is file pdf convert to high quality png
        if file_path.lower().endswith('.pdf'):
            pages = convert_from_path(file_path, dpi=300)
            if pages:
                temp_image_path = "temp_converted_image.png"
                pages[0].save(temp_image_path, 'PNG')
                file_path = temp_image_path

        self.original_path = file_path
        # store the opened original image for later resizing/display
        self.original_image = Image.open(file_path).convert("RGB")
        self.ela_image = self.perform_ela(self.original_image, file_path)

        self.highlighted_image = None
        self.highlighted_ela_image = None

        # call the correctly-named updater
        self.update_zoomed_images()
        self.display_metadata(file_path)


    def perform_ela(self, image, file_path, quality = 90):
        """ Important function for performing ELA on the image
        Algorithm : 1. Save the image at a lower quality
                    2. Compute the difference between the original and compressed image
                    3. Scale the difference to enhance visibility
        parameters:
            image : PIL.Image object : Original Image
            file_path : str : Path to the original image file
            quality : int : Quality for JPEG compression (1-100)
        """

        temp_filename = "temp_ela.jpg"
        image.save(temp_filename, 'JPEG', quality=quality)
        compressed_image = Image.open(temp_filename)

        ela_image = ImageChops.difference(image, compressed_image)
        extrema = ela_image.getextrema()
        max_diff = max([ex[1] for ex in extrema])

        scale = 255.0 / max_diff if max_diff != 0 else 1
        ela_image = ImageEnhance.Brightness(ela_image).enhance(scale)
        os.remove(temp_filename)

        return ela_image
    
    def update_zoomed_images(self):
        if not self.original_image or not self.ela_image:
            return
        
        original = Image.open(self.original_path).convert("RGB")
        w, h = original.size

        resized_original = original.resize((int(w * self.zoom_level), int(h * self.zoom_level)))
        original_tk = ImageTk.PhotoImage(resized_original)
        self.original_panel.configure(image=original_tk)
        self.original_panel.image = original_tk

        if self.highlighted_image:
            overlay_resized = self.highlighted_image.resize((int(w * self.zoom_level), int(h * self.zoom_level)))
            overlay_tk = ImageTk.PhotoImage(overlay_resized)
            self.overlay_panel.configure(image=overlay_tk)
            self.overlay_panel.image = overlay_tk

        if self.highlighted_ela_image:
            ela_highlighted_resized = self.highlighted_ela_image.resize((int(w * self.zoom_level), int(h * self.zoom_level)))
            ela_highlighted_tk = ImageTk.PhotoImage(ela_highlighted_resized)
            self.ela_panel.configure(image=ela_highlighted_tk)
            self.ela_panel.image = ela_highlighted_tk
        else:
            ela_resized = self.ela_image.resize((int(w * self.zoom_level), int(h * self.zoom_level)))
            ela_tk = ImageTk.PhotoImage(ela_resized)
            self.ela_panel.configure(image=ela_tk)
            self.ela_panel.image = ela_tk

        self.image_frame.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

    def zoom_in(self):
        self.zoom_level += self.zoom_step
        self.update_zoomed_images()

    def zoom_out(self):
        if self.zoom_level > self.zoom_step:
            self.zoom_level -= self.zoom_step
            self.update_zoomed_images()

    def highlight_forgery(self, threshold=50):
        if not self.ela_image:
            return
        
        ela_np = np.array(self.ela_image)
        mask = np.max(ela_np, axis=2) > threshold

        original = Image.open(self.original_path).convert("RGB")
        draw_original = ImageDraw.Draw(original)

        ela_highlighted = self.ela_image.copy()
        draw_ela = ImageDraw.Draw(ela_highlighted)

        h, w = mask.shape
        for y in range(0,h, 10):
            for x in range(0,w, 10):
                if mask[y:y+10, x:x+10].mean() > 0.3:
                    draw_original.rectangle([x, y, x+10, y+10], outline="red", width=3)
                    draw_ela.rectangle([x, y, x+10, y+10], outline="red", width=3)
            
        self.highlighted_image = original
        self.highlighted_ela_image = ela_highlighted
        self.update_zoomed_images()

    def display_metadata(self, file_path):
        self.meta_text.delete(1.0, tk.END)
        try:
            image = Image.open(file_path)
            info = image._getexif()
            if info:
                for tag, value in info.items():
                    tag_name = TAGS.get(tag, tag)
                    self.meta_text.insert(tk.END, f"{tag_name}: {value}\n")
            else:
                self.meta_text.insert(tk.END, "No metadata found.")
        except Exception as e:
            self.meta_text.insert(tk.END, f"Error reading metadata: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ELA_APP(root)
    root.mainloop()