"""
SeedSafe GUI
--------------
CustomTkinter-based interface. Premium dark theme, Telegram-inspired.
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import vault
from . import file_format
from . import crypto_engine

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------
ACCENT = "#2AABEE"        # Telegram blue
ACCENT_HOVER = "#1E96D6"
BG_DARK = "#0E1621"       # Telegram dark bg
BG_PANEL = "#17212B"
BG_FIELD = "#1F2C38"
TEXT_MUTED = "#8296A8"
SUCCESS = "#4FCE5D"
DANGER = "#E96B6B"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

FONT_FAMILY = "Segoe UI" if os.name == "nt" else "Helvetica"


class SeedBox(ctk.CTkFrame):
    """A single labeled word-entry box, e.g. '1. word'."""

    def __init__(self, master, index, **kwargs):
        super().__init__(master, fg_color=BG_FIELD, corner_radius=8, **kwargs)
        self.grid_columnconfigure(1, weight=1)

        self.label = ctk.CTkLabel(
            self, text=f"{index}", width=24, text_color=TEXT_MUTED,
            font=(FONT_FAMILY, 12, "bold")
        )
        self.label.grid(row=0, column=0, padx=(10, 2), pady=8)

        self.entry = ctk.CTkEntry(
            self, placeholder_text="word", fg_color="transparent",
            border_width=0, font=(FONT_FAMILY, 13)
        )
        self.entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=8)

    def get(self):
        return self.entry.get().strip()

    def set(self, value):
        self.entry.delete(0, "end")
        self.entry.insert(0, value or "")


class SeedGrid(ctk.CTkFrame):
    """Dynamically generated grid of SeedBox widgets."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.boxes = []
        self.seed_type = 12
        self.build(12)

    def build(self, seed_type: int):
        for b in self.boxes:
            b.destroy()
        self.boxes = []
        self.seed_type = seed_type

        columns = 3 if seed_type == 12 else 4
        for i in range(seed_type):
            box = SeedBox(self, i + 1)
            row, col = divmod(i, columns)
            box.grid(row=row, column=col, padx=4, pady=4, sticky="ew")
            self.boxes.append(box)

        for c in range(columns):
            self.grid_columnconfigure(c, weight=1)

    def get_words(self):
        return [b.get() for b in self.boxes]

    def set_words(self, words):
        for b, w in zip(self.boxes, words):
            b.set(w)


class EncryptTab(ctk.CTkFrame):
    def __init__(self, master, status_callback, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.status_callback = status_callback

        self.seed_type_var = tk.StringVar(value="12")

        header = ctk.CTkLabel(self, text="Encrypt Seed Phrase",
                               font=(FONT_FAMILY, 18, "bold"))
        header.pack(anchor="w", padx=4, pady=(4, 12))

        type_frame = ctk.CTkFrame(self, fg_color="transparent")
        type_frame.pack(fill="x", padx=4, pady=(0, 12))

        self.radio_12 = ctk.CTkRadioButton(
            type_frame, text="12 Words", variable=self.seed_type_var, value="12",
            command=self.on_type_change, fg_color=ACCENT, hover_color=ACCENT_HOVER
        )
        self.radio_12.pack(side="left", padx=(0, 20))

        self.radio_24 = ctk.CTkRadioButton(
            type_frame, text="24 Words", variable=self.seed_type_var, value="24",
            command=self.on_type_change, fg_color=ACCENT, hover_color=ACCENT_HOVER
        )
        self.radio_24.pack(side="left")

        self.grid_container = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=12)
        self.grid_container.pack(fill="x", padx=4, pady=(0, 16))

        self.seed_grid = SeedGrid(self.grid_container)
        self.seed_grid.pack(fill="x", padx=12, pady=12)

        # Password
        self.password_entry = ctk.CTkEntry(
            self, placeholder_text="Password", show="•",
            fg_color=BG_FIELD, border_width=0, height=40, font=(FONT_FAMILY, 13)
        )
        self.password_entry.pack(fill="x", padx=4, pady=(0, 10))

        # Magic number
        self.magic_entry = ctk.CTkEntry(
            self, placeholder_text="Magic Number (integer)",
            fg_color=BG_FIELD, border_width=0, height=40, font=(FONT_FAMILY, 13)
        )
        self.magic_entry.pack(fill="x", padx=4, pady=(0, 10))

        # Notes
        self.notes_entry = ctk.CTkTextbox(
            self, fg_color=BG_FIELD, border_width=0, height=70, font=(FONT_FAMILY, 13)
        )
        self.notes_entry.pack(fill="x", padx=4, pady=(0, 16))
        self._set_notes_placeholder()

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=4)

        self.encrypt_btn = ctk.CTkButton(
            btn_frame, text="Encrypt & Save", height=44,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            font=(FONT_FAMILY, 14, "bold"),
            command=self.on_encrypt_clicked
        )
        self.encrypt_btn.pack(fill="x")

    def _set_notes_placeholder(self):
        self.notes_entry.insert("1.0", "")

    def on_type_change(self):
        seed_type = int(self.seed_type_var.get())
        self.seed_grid.build(seed_type)

    def on_encrypt_clicked(self):
        self.encrypt_btn.configure(state="disabled", text="Encrypting...")
        self.status_callback("", None)
        threading.Thread(target=self._encrypt_worker, daemon=True).start()

    def _encrypt_worker(self):
        try:
            seed_type = int(self.seed_type_var.get())
            words = self.seed_grid.get_words()
            password = self.password_entry.get()
            magic_number = self.magic_entry.get().strip()
            notes = self.notes_entry.get("1.0", "end").strip()

            file_bytes = vault.encrypt_seed(seed_type, words, password, magic_number, notes)

            self.after(0, self._prompt_save, file_bytes)
        except (vault.ValidationError, crypto_engine.CryptoError) as e:
            self.after(0, self._on_error, str(e))
        except Exception as e:
            self.after(0, self._on_error, f"Unexpected error: {e}")

    def _prompt_save(self, file_bytes):
        self.encrypt_btn.configure(state="normal", text="Encrypt & Save")
        path = filedialog.asksaveasfilename(
            defaultextension=".xxxx",
            filetypes=[("SeedSafe File", "*.xxxx")],
            title="Save Encrypted Seed"
        )
        if not path:
            self.status_callback("Save cancelled.", "muted")
            return
        if not path.endswith(".xxxx"):
            path += ".xxxx"
        try:
            with open(path, "wb") as f:
                f.write(file_bytes)
            self.status_callback(f"Saved: {os.path.basename(path)}", "success")
        except OSError as e:
            self._on_error(f"Failed to write file: {e}")

    def _on_error(self, message):
        self.encrypt_btn.configure(state="normal", text="Encrypt & Save")
        self.status_callback(message, "error")


class DecryptTab(ctk.CTkFrame):
    def __init__(self, master, status_callback, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.status_callback = status_callback
        self.loaded_path = None
        self.loaded_bytes = None

        header = ctk.CTkLabel(self, text="Decrypt Seed Phrase",
                               font=(FONT_FAMILY, 18, "bold"))
        header.pack(anchor="w", padx=4, pady=(4, 12))

        load_frame = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=12)
        load_frame.pack(fill="x", padx=4, pady=(0, 16))

        self.file_label = ctk.CTkLabel(
            load_frame, text="No file loaded", text_color=TEXT_MUTED,
            font=(FONT_FAMILY, 13)
        )
        self.file_label.pack(side="left", padx=16, pady=14)

        self.load_btn = ctk.CTkButton(
            load_frame, text="Load .xxxx File", width=140, height=32,
            fg_color=BG_FIELD, hover_color=ACCENT, command=self.on_load_clicked
        )
        self.load_btn.pack(side="right", padx=16, pady=14)

        self.password_entry = ctk.CTkEntry(
            self, placeholder_text="Password", show="•",
            fg_color=BG_FIELD, border_width=0, height=40, font=(FONT_FAMILY, 13)
        )
        self.password_entry.pack(fill="x", padx=4, pady=(0, 10))

        self.magic_entry = ctk.CTkEntry(
            self, placeholder_text="Magic Number (integer)",
            fg_color=BG_FIELD, border_width=0, height=40, font=(FONT_FAMILY, 13)
        )
        self.magic_entry.pack(fill="x", padx=4, pady=(0, 10))

        self.decrypt_btn = ctk.CTkButton(
            self, text="Decrypt", height=44,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            font=(FONT_FAMILY, 14, "bold"),
            command=self.on_decrypt_clicked
        )
        self.decrypt_btn.pack(fill="x", padx=4, pady=(6, 16))

        # Results area (hidden until decrypt succeeds)
        self.result_container = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=12)
        self.seed_grid = SeedGrid(self.result_container)
        self.seed_grid.pack(fill="x", padx=12, pady=12)

        self.notes_label = ctk.CTkLabel(
            self.result_container, text="Notes:", text_color=TEXT_MUTED,
            font=(FONT_FAMILY, 12, "bold"), anchor="w"
        )
        self.notes_display = ctk.CTkTextbox(
            self.result_container, fg_color=BG_FIELD, border_width=0,
            height=70, font=(FONT_FAMILY, 13)
        )

    def on_load_clicked(self):
        path = filedialog.askopenfilename(
            filetypes=[("SeedSafe File", "*.xxxx"), ("All Files", "*.*")],
            title="Load Encrypted Seed"
        )
        if not path:
            return
        try:
            with open(path, "rb") as f:
                self.loaded_bytes = f.read()
            self.loaded_path = path
            self.file_label.configure(text=os.path.basename(path), text_color="white")
            self.status_callback("", None)
        except OSError as e:
            self.status_callback(f"Failed to read file: {e}", "error")

    def on_decrypt_clicked(self):
        if not self.loaded_bytes:
            self.status_callback("Please load a .xxxx file first.", "error")
            return
        self.decrypt_btn.configure(state="disabled", text="Decrypting...")
        self.status_callback("", None)
        threading.Thread(target=self._decrypt_worker, daemon=True).start()

    def _decrypt_worker(self):
        try:
            password = self.password_entry.get()
            magic_number = self.magic_entry.get().strip()
            payload = vault.decrypt_seed(self.loaded_bytes, password, magic_number)
            self.after(0, self._display_result, payload)
        except (vault.ValidationError, crypto_engine.CryptoError,
                file_format.FileFormatError) as e:
            self.after(0, self._on_error, str(e))
        except Exception as e:
            self.after(0, self._on_error, f"Unexpected error: {e}")

    def _display_result(self, payload):
        self.decrypt_btn.configure(state="normal", text="Decrypt")
        seed_type = payload.get("seed_type", 12)
        words = payload.get("words", [])
        notes = payload.get("notes", "")

        self.seed_grid.build(seed_type)
        self.seed_grid.set_words(words)

        self.notes_label.pack(anchor="w", padx=12, pady=(0, 4))
        self.notes_display.configure(state="normal")
        self.notes_display.delete("1.0", "end")
        self.notes_display.insert("1.0", notes)
        self.notes_display.configure(state="disabled")
        self.notes_display.pack(fill="x", padx=12, pady=(0, 12))

        self.result_container.pack(fill="x", padx=4, pady=(0, 16))
        self.status_callback("Decryption successful.", "success")

    def _on_error(self, message):
        self.decrypt_btn.configure(state="normal", text="Decrypt")
        self.result_container.pack_forget()
        self.status_callback(message, "error")


class SeedSafeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SeedSafe")
        self.geometry("560x760")
        self.minsize(480, 640)
        self.configure(fg_color=BG_DARK)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 8))

        title = ctk.CTkLabel(
            header, text="SeedSafe", font=(FONT_FAMILY, 24, "bold"), text_color="white"
        )
        title.pack(side="left")

        subtitle = ctk.CTkLabel(
            header, text=".xxxx", font=(FONT_FAMILY, 14), text_color=ACCENT
        )
        subtitle.pack(side="left", padx=(8, 0), pady=(6, 0))

        # Tabs
        self.tabview = ctk.CTkTabview(
            self, fg_color=BG_PANEL, segmented_button_fg_color=BG_FIELD,
            segmented_button_selected_color=ACCENT,
            segmented_button_selected_hover_color=ACCENT_HOVER,
            corner_radius=14
        )
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        self.tabview.add("Encrypt")
        self.tabview.add("Decrypt")

        self.encrypt_tab = EncryptTab(self.tabview.tab("Encrypt"), self.set_status)
        self.encrypt_tab.pack(fill="both", expand=True, padx=10, pady=10)

        self.decrypt_tab = DecryptTab(self.tabview.tab("Decrypt"), self.set_status)
        self.decrypt_tab.pack(fill="both", expand=True, padx=10, pady=10)

        # Status bar
        self.status_label = ctk.CTkLabel(
            self, text="", font=(FONT_FAMILY, 12), text_color=TEXT_MUTED
        )
        self.status_label.pack(fill="x", padx=24, pady=(0, 16))

    def set_status(self, message, kind):
        color = TEXT_MUTED
        if kind == "success":
            color = SUCCESS
        elif kind == "error":
            color = DANGER
        self.status_label.configure(text=message, text_color=color)


def run():
    app = SeedSafeApp()
    app.mainloop()


if __name__ == "__main__":
    run()
