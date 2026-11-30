"""Identidade visual compartilhada com a plataforma."""
from pathlib import Path
import tkinter as tk
from . import __version__

ASSETS = Path(__file__).resolve().parent / "assets"


def install_brand(root):
    image = tk.PhotoImage(master=root, file=str(ASSETS / "brand.png"))
    root.iconphoto(True, image)
    root.brand_image = image
    return image


def mark(parent, root, background="#f3f1ec"):
    return tk.Label(parent, image=root.brand_image, bg=background, borderwidth=0)


def about(root):
    window = tk.Toplevel(root)
    window.title("Sobre o Face Recognition")
    window.configure(bg="#f3f1ec")
    window.resizable(False, False)
    window.transient(root)
    window.iconphoto(False, root.brand_image)
    mark(window, root).pack(padx=28, pady=(24, 8))
    tk.Label(window, text="Face Recognition Studio", bg="#f3f1ec", fg="#283345", font=("Georgia", 18, "bold")).pack(padx=28)
    tk.Label(window, text=f"Versão {__version__} | Presença local supervisionada", bg="#f3f1ec", fg="#505e71").pack(padx=28, pady=8)
    tk.Label(window, text="Biometria e histórico permanecem no dispositivo.", bg="#f3f1ec", fg="#505e71").pack(padx=28, pady=(0, 8))
    tk.Button(window, text="Fechar", command=window.destroy, bg="#53617a", fg="white", activebackground="#39465c", activeforeground="white", relief="flat", padx=16, pady=6).pack(pady=(4, 20))
