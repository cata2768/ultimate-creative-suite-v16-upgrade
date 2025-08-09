import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageEnhance, ImageFilter
import os
import io
import traceback

# Încearcă să folosești ttkbootstrap dacă există pentru design mai modern
try:
    import ttkbootstrap as ttkb
    BOOTSTRAP_AVAILABLE = True
except ImportError:
    BOOTSTRAP_AVAILABLE = False

# --- Helperi pentru imagine ---
def open_image(path):
    return Image.open(path).convert("RGBA")

def save_image(img, path):
    img.save(path)

def resize_image(img, maxsize=(512, 512)):
    img = img.copy()
    img.thumbnail(maxsize, Image.LANCZOS)
    return img

def apply_brightness(img, value):
    enhancer = ImageEnhance.Brightness(img)
    return enhancer.enhance(value)

def apply_contrast(img, value):
    enhancer = ImageEnhance.Contrast(img)
    return enhancer.enhance(value)

def apply_color(img, value):
    enhancer = ImageEnhance.Color(img)
    return enhancer.enhance(value)

def apply_sharpness(img, value):
    enhancer = ImageEnhance.Sharpness(img)
    return enhancer.enhance(value)

def apply_blur(img, value):
    if value == 0:
        return img
    return img.filter(ImageFilter.GaussianBlur(radius=value))

def apply_filters(img, brightness, contrast, color, sharpness, blur):
    img = apply_brightness(img, brightness)
    img = apply_contrast(img, contrast)
    img = apply_color(img, color)
    img = apply_sharpness(img, sharpness)
    img = apply_blur(img, blur)
    return img

# --- Clasa principală a aplicației ---
class CreativeSuiteApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ultimate Creative Suite v16.1 UPGRADED")
        self._set_icon()
        self._init_vars()
        self._build_gui()
        self._create_status_bar()
        self._reset_state()

    def _set_icon(self):
        try:
            self.root.iconbitmap("icon.ico")
        except Exception:
            pass  # Ignoră dacă lipsește

    def _init_vars(self):
        self.tabs = {}
        self.img = None
        self.tk_img = None
        self.img_path = None
        self.processed_effect = None
        self.previous_effect = None
        self.undo_stack = []
        self.redo_stack = []
        # Setări default pentru fiecare tab
        self.tab_settings = {
            'Brightness': {"brightness": 1.0, "contrast": 1.0, "color": 1.0, "sharpness": 1.0, "blur": 0},
            'Contrast': {"brightness": 1.0, "contrast": 1.0, "color": 1.0, "sharpness": 1.0, "blur": 0},
            'Color': {"brightness": 1.0, "contrast": 1.0, "color": 1.0, "sharpness": 1.0, "blur": 0},
            'Sharpness': {"brightness": 1.0, "contrast": 1.0, "color": 1.0, "sharpness": 1.0, "blur": 0},
            'Blur': {"brightness": 1.0, "contrast": 1.0, "color": 1.0, "sharpness": 1.0, "blur": 0},
        }
        self.current_tab = "Brightness"

    def _build_gui(self):
        # --- Meniu ---
        menubar = tk.Menu(self.root)
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="Open Image...", command=self.open_image_dialog)
        filemenu.add_command(label="Save As...", command=self.save_as_dialog)
        filemenu.add_separator()
        filemenu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=filemenu)
        self.root.config(menu=menubar)

        # --- Notebook Tabs ---
        if BOOTSTRAP_AVAILABLE:
            self.notebook = ttkb.Notebook(self.root, bootstyle="primary")
        else:
            self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=(4,0))

        # --- Tabs + Glisoare ---
        for tab_name in self.tab_settings.keys():
            frame = ttk.Frame(self.notebook)
            self.tabs[tab_name] = frame
            self.notebook.add(frame, text=tab_name)
            self._populate_tab(frame, tab_name)

        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

        # --- Panou imagine ---
        self.image_panel = ttk.Label(self.root)
        self.image_panel.pack(side=tk.TOP, pady=8)

        # --- Butoane Undo/Redo ---
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(side=tk.TOP, fill=tk.X, padx=8)
        self.undo_btn = ttk.Button(btn_frame, text="Undo", command=self.undo, state=tk.DISABLED)
        self.undo_btn.pack(side=tk.LEFT, padx=(0,5))
        self.redo_btn = ttk.Button(btn_frame, text="Redo", command=self.redo, state=tk.DISABLED)
        self.redo_btn.pack(side=tk.LEFT)

    def _create_status_bar(self):
        self.status_bar = ttk.Frame(self.root)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_label = ttk.Label(self.status_bar, text="Ready.")
        self.status_label.pack(side=tk.LEFT, padx=8)
        self.progress_bar = ttk.Progressbar(self.status_bar, orient="horizontal", mode="determinate", maximum=100, length=180)
        self.progress_bar.pack(side=tk.RIGHT, padx=8)

    def _populate_tab(self, frame, tab_name):
        # Fiecare tab: 5 glisoare
        settings = self.tab_settings[tab_name]
        self.sliders = getattr(self, 'sliders', {})
        self.sliders[tab_name] = {}

        def slider_row(label, varname, from_, to, resolution, row, fmt):
            val = tk.DoubleVar(value=settings[varname])
            s = ttk.Scale(frame, from_=from_, to=to, orient="horizontal", variable=val, command=lambda e, t=tab_name: self.on_slider_change(t))
            s.grid(row=row, column=1, sticky="we", padx=8, pady=3)
            lbl = ttk.Label(frame, text=label)
            lbl.grid(row=row, column=0, sticky="w", padx=(8,2))
            val_label = ttk.Label(frame, text=fmt.format(val.get()))
            val_label.grid(row=row, column=2, sticky="e", padx=(2,8))

            def update_label(*_):
                val_label.config(text=fmt.format(val.get()))
            val.trace_add("write", update_label)

            self.sliders[tab_name][varname] = val

        frame.columnconfigure(1, weight=1)
        slider_row("Brightness", "brightness", 0.2, 3.0, 0.01, 0, "{:.2f}")
        slider_row("Contrast", "contrast", 0.2, 3.0, 0.01, 1, "{:.2f}")
        slider_row("Color", "color", 0.0, 3.0, 0.01, 2, "{:.2f}")
        slider_row("Sharpness", "sharpness", 0.0, 5.0, 0.01, 3, "{:.2f}")
        slider_row("Blur", "blur", 0.0, 10.0, 0.01, 4, "{:.2f}")

        # Reset tab settings button
        reset_btn = ttk.Button(frame, text="Reset tab", command=lambda t=tab_name: self.reset_tab_settings(t))
        reset_btn.grid(row=5, column=0, columnspan=3, pady=(5,2))

    def open_image_dialog(self):
        path = filedialog.askopenfilename(
            title="Open Image",
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.tiff"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            img = open_image(path)
        except Exception as e:
            messagebox.showerror("Eroare deschidere", f"Nu pot deschide imaginea:\n{e}")
            return
        self.img_path = path
        self.img = resize_image(img)
        self.processed_effect = self.img.copy()
        self.previous_effect = self.img.copy()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.reset_all_tabs()
        self.show_image()
        self.show_processing_message(f"Loaded: {os.path.basename(path)}", is_error=False, progress_value=0)

    def save_as_dialog(self):
        if self.processed_effect is None:
            messagebox.showinfo("Salvare", "Nu există imagine de salvat!")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg;*.jpeg"), ("BMP", "*.bmp"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            save_image(self.processed_effect, path)
            self.show_processing_message(f"Saved: {os.path.basename(path)}", is_error=False, progress_value=100)
        except Exception as e:
            messagebox.showerror("Eroare salvare", f"Nu pot salva:\n{e}")

    def show_image(self):
        if self.processed_effect is None:
            self.image_panel.config(image=None, text="(No Image)")
            return
        # Redimensionează pentru panou
        show_img = resize_image(self.processed_effect, maxsize=(360, 360))
        self.tk_img = ImageTk.PhotoImage(show_img)
        self.image_panel.config(image=self.tk_img)
        self.image_panel.image = self.tk_img

    def on_tab_change(self, event):
        idx = self.notebook.index(self.notebook.select())
        tab_name = self.notebook.tab(idx, option="text")
        self.current_tab = tab_name
        self.update_sliders_from_settings(tab_name)
        self.show_processing_message(f"Tab: {tab_name}", is_error=False, progress_value=0)

    def on_slider_change(self, tab_name):
        if self.img is None:
            return
        self._push_undo()
        vals = self.get_current_slider_values(tab_name)
        self.tab_settings[tab_name] = vals.copy()
        self.processed_effect = apply_filters(self.img.copy(), **vals)
        self.show_image()
        self.show_processing_message(f"{tab_name} updated.", is_error=False, progress_value=50)
        self.redo_stack.clear()
        self.undo_btn.config(state=tk.NORMAL)
        self.redo_btn.config(state=tk.DISABLED)

    def get_current_slider_values(self, tab_name):
        return {k: v.get() for k, v in self.sliders[tab_name].items()}

    def update_sliders_from_settings(self, tab_name):
        vals = self.tab_settings[tab_name]
        for k, v in self.sliders[tab_name].items():
            v.set(vals[k])

    def reset_tab_settings(self, tab_name):
        defaults = {"brightness": 1.0, "contrast": 1.0, "color": 1.0, "sharpness": 1.0, "blur": 0}
        self.tab_settings[tab_name] = defaults.copy()
        self.update_sliders_from_settings(tab_name)
        self.on_slider_change(tab_name)

    def reset_all_tabs(self):
        for tab_name in self.tab_settings:
            self.reset_tab_settings(tab_name)

    def _reset_state(self):
        self.img = None
        self.tk_img = None
        self.img_path = None
        self.processed_effect = None
        self.previous_effect = None
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.show_image()
        self.show_processing_message("Ready.", is_error=False, progress_value=0)
        self.undo_btn.config(state=tk.DISABLED)
        self.redo_btn.config(state=tk.DISABLED)

    def _push_undo(self):
        if self.processed_effect is not None:
            self.undo_stack.append(self.processed_effect.copy())
            if len(self.undo_stack) > 50:
                self.undo_stack.pop(0)  # menține stack-ul la max 50 pași

    def undo(self):
        if not self.undo_stack:
            return
        self.redo_stack.append(self.processed_effect.copy())
        self.processed_effect = self.undo_stack.pop()
        self.show_image()
        self.show_processing_message("Undo.", is_error=False, progress_value=0)
        self.redo_btn.config(state=tk.NORMAL)
        if not self.undo_stack:
            self.undo_btn.config(state=tk.DISABLED)

    def redo(self):
        if not self.redo_stack:
            return
        self.undo_stack.append(self.processed_effect.copy())
        self.processed_effect = self.redo_stack.pop()
        self.show_image()
        self.show_processing_message("Redo.", is_error=False, progress_value=0)
        self.undo_btn.config(state=tk.NORMAL)
        if not self.redo_stack:
            self.redo_btn.config(state=tk.DISABLED)

    def show_processing_message(self, message, is_error=False, progress_value=None):
        self.status_label.config(text=message)
        if is_error:
            self.progress_bar.stop()
            self.progress_bar['value'] = 0
            self.status_label.config(foreground="red")
        else:
            self.status_label.config(foreground="black")
            if progress_value is not None:
                self.progress_bar.stop()
                self.progress_bar['value'] = progress_value
            else:
                self.progress_bar.start()
        self.root.update_idletasks()

    def on_processing_complete(self, result):
        if result is None:
            self.show_processing_message("Operațiune anulată sau eșuată.", is_error=True)
            return
        self.previous_effect = self.processed_effect
        self.processed_effect = result[0] if isinstance(result, tuple) else result
        self.show_image()
        self.show_processing_message("Gata.", progress_value=100)
        self.undo_btn.config(state=tk.NORMAL)

    def on_processing_error(self, error):
        self.show_processing_message(f"Eroare: {error}", is_error=True)
        messagebox.showerror("Eroare de Procesare", f"A apărut o eroare:\n{error}")
        traceback.print_exc()

# --- Funcția main pentru pornirea aplicației ---
def main():
    print("Pornesc Ultimate Creative Suite v16.1 UPGRADE...")
    try:
        if BOOTSTRAP_AVAILABLE:
            root = ttkb.Window(themename="darkly")
        else:
            root = tk.Tk()
            style = ttk.Style(root)
            try:
                style.theme_use('clam')
            except tk.TclError:
                print("Tema 'clam' nu este disponibilă, se folosește tema implicită.")
        app = CreativeSuiteApp(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Eroare la Pornire",
                            f"A apărut o eroare neașteptată la pornirea aplicației:\n{e}\n"
                            "Vă rugăm să verificați consola pentru mai multe detalii.")
        traceback.print_exc()

if __name__ == "__main__":
    main()