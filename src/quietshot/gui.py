"""Graphical user interface for quietshot.

This module provides a simple full‑screen GUI built with Tkinter that
allows a user to pick an input image, select an output directory using
a directory chooser and then run the quietshot processing pipeline. The
selected output directory is persisted between sessions in a small
configuration file placed in the user's home directory so that the
last used destination is remembered.

Run it via the ``quietshot-gui`` command (see the ``pyproject.toml``
entry point).
"""

from __future__ import annotations

import json
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Any, Dict

from .processing import process_image


# Path to the configuration file. This stores the last output directory.
CONFIG_FILE = Path.home() / ".quietshot_config.json"


def _load_last_output_dir() -> str:
    """Load the last used output directory from the config file.

    Returns the stored directory if present and valid. If no configuration
    exists or parsing fails, the user's home directory is returned.
    """
    try:
        if CONFIG_FILE.is_file():
            with CONFIG_FILE.open("r", encoding="utf-8") as f:
                data: Dict[str, Any] = json.load(f)
            # Ensure it's a string and directory exists
            candidate = data.get("last_output_dir", "")
            if candidate and Path(candidate).is_dir():
                return candidate
    except Exception:
        # Ignore corrupt config
        pass
    return str(Path.home())


def _save_last_output_dir(directory: str) -> None:
    """Persist the given directory as the last used output destination."""
    try:
        with CONFIG_FILE.open("w", encoding="utf-8") as f:
            json.dump({"last_output_dir": directory}, f)
    except Exception:
        # Fail silently on save errors; it's just a convenience
        pass


def _make_main_window() -> tk.Tk:
    """Create and configure the main Tkinter window for the GUI.

    The window starts in full‑screen mode. Users can exit full‑screen via
    the Escape key.
    """
    root = tk.Tk()
    root.title("Quietshot")
    # Fullscreen attributes
    # On many platforms '-fullscreen' toggles full‑screen; if not
    # available, fallback to maximised window.
    try:
        root.attributes("-fullscreen", True)
    except Exception:
        root.state("zoomed")
    # Allow ESC to exit full‑screen
    def toggle_fullscreen(event: Any) -> None:
        current = bool(root.attributes("-fullscreen"))
        root.attributes("-fullscreen", not current)
    root.bind("<Escape>", toggle_fullscreen)
    return root


def main() -> None:
    """Launch the quietshot GUI.

    The user can select an input image, choose an output directory and
    trigger processing. The last output directory is remembered across
    runs.
    """
    root = _make_main_window()

    # State variables
    input_path_var = tk.StringVar()
    output_dir_var = tk.StringVar(value=_load_last_output_dir())

    # Helper functions for file/directory selection
    def browse_input() -> None:
        filename = filedialog.askopenfilename(
            title="Select input image",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff *.gif"),
                ("All files", "*.*"),
            ],
        )
        if filename:
            input_path_var.set(filename)

    def browse_output_dir() -> None:
        directory = filedialog.askdirectory(
            title="Select output directory",
            initialdir=output_dir_var.get() or str(Path.home()),
        )
        if directory:
            output_dir_var.set(directory)
            _save_last_output_dir(directory)

    def run_processing() -> None:
        input_path = input_path_var.get()
        output_dir = output_dir_var.get()
        if not input_path:
            messagebox.showerror("No input", "Please choose an input image.")
            return
        if not output_dir:
            messagebox.showerror("No output directory", "Please choose an output directory.")
            return
        input_path_obj = Path(input_path)
        # Build output filename: original stem + _quiet + original suffix
        output_path = Path(output_dir) / f"{input_path_obj.stem}_quiet{input_path_obj.suffix}"
        try:
            process_image(
                str(input_path_obj),
                str(output_path),
            )
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to process image:\n{exc}")
            return
        messagebox.showinfo("Done", f"Processed image saved to:\n{output_path}")

    # Build the UI layout using a simple grid
    # We'll use a vertical layout with labels, entries and buttons
    container = tk.Frame(root, padx=40, pady=40)
    container.pack(expand=True)

    # Row 0: input selection
    tk.Label(container, text="Input image:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(container, textvariable=input_path_var, width=80).grid(row=0, column=1, padx=5, pady=5)
    tk.Button(container, text="Browse…", command=browse_input).grid(row=0, column=2, padx=5, pady=5)

    # Row 1: output directory selection
    tk.Label(container, text="Output directory:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(container, textvariable=output_dir_var, width=80).grid(row=1, column=1, padx=5, pady=5)
    tk.Button(container, text="Browse…", command=browse_output_dir).grid(row=1, column=2, padx=5, pady=5)

    # Row 2: run button
    tk.Button(container, text="Process", command=run_processing, height=2, width=20).grid(row=2, column=1, pady=30)

    # Centre the container
    container.grid_columnconfigure(1, weight=1)

    root.mainloop()


if __name__ == "__main__":
    main()