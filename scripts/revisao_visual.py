"""Capture real Tkinter windows using a temporary, empty local database."""
import os
from pathlib import Path
import tempfile
import tkinter as tk
from unittest.mock import patch

from PIL import ImageGrab
from face_capture.operations import OperationsApp
from face_capture.storage import Store
from face_capture.ui import App
from face_capture.engines import DemoEngine


def capture(root, target):
    root.update_idletasks()
    root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    w, h = root.winfo_width(), root.winfo_height()
    assert w >= 800 and h >= 610
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(target)


def main():
    output = Path(os.environ.get("REVIEW_OUTPUT", "/tmp/face-desktop-review"))
    output.mkdir(parents=True, exist_ok=True)
    prefix = os.environ.get("REVIEW_PREFIX", "depois")
    with tempfile.TemporaryDirectory() as directory:
        root = tk.Tk()
        # The capture must not contact the live API or use a webcam.
        with patch.object(OperationsApp, "refresh_cloud", lambda self: None):
            app = OperationsApp(root, Store(Path(directory) / "review.sqlite3"))
        try:
            root.geometry("1170x780+20+20")
            for index, name in enumerate(("operacao", "pessoas", "relatorios")):
                app.tabs.select(index)
                capture(root, output / f"{prefix}-{name}.png")
            if hasattr(app, "people_canvas"):
                root.geometry("960x690+20+20")
                app.tabs.select(app.people_tab)
                root.update()
                app.people_canvas.yview_moveto(1)
                capture(root, output / f"{prefix}-pessoas-minimo.png")
        finally:
            app.close()
    root = tk.Tk()
    app = App(root, DemoEngine(), 0, simulated=True)
    try:
        root.geometry("1000x690+20+20")
        capture(root, output / f"{prefix}-demonstracao.png")
    finally:
        app.close()


if __name__ == "__main__":
    main()
