"""Inicializador desktop para distribuição e instalação local."""
import sys

from .__main__ import main
from .brand import install_brand, mark, about


def launch() -> int:
    if len(sys.argv) > 1:
        return main()

    import tkinter as tk
    from tkinter import messagebox, ttk

    root = tk.Tk()
    root.title("Face Recognition Studio")
    root.geometry("580x490")
    root.resizable(False, False)
    root.configure(bg="#101827")
    install_brand(root)
    mark(root, root).pack(anchor="w", padx=28, pady=(12, 0))
    choice = None

    def select(value):
        nonlocal choice
        choice = value
        root.destroy()

    tk.Label(root, text="FACE RECOGNITION  /  STUDIO", bg="#101827", fg="#8fb7ff",
             font=("Arial", 11, "bold")).pack(anchor="w", padx=28, pady=(24, 6))
    tk.Label(root, text="Central de presença", bg="#101827", fg="#f0f4fb",
             font=("Arial", 22, "bold")).pack(anchor="w", padx=28)
    tk.Label(root, text="Escolha o modo. O cadastro biométrico é opcional.",
             bg="#101827", fg="#afbdd0", font=("Arial", 11)).pack(anchor="w", padx=28, pady=(5, 18))
    ttk.Button(root, text="Abrir central de presença", command=lambda: select("operations")).pack(fill="x", padx=28, pady=5, ipady=6)
    ttk.Button(root, text="Simulação sem câmera", command=lambda: select("demo")).pack(fill="x", padx=28, pady=5, ipady=6)
    ttk.Button(root, text="Comparação clássica (câmera)", command=lambda: select("lbph")).pack(fill="x", padx=28, pady=5, ipady=6)
    tk.Label(root, text="Versão 0.3.2 • terminal supervisionado e uso local",
             bg="#101827", fg="#afbdd0", font=("Arial", 10)).pack(anchor="w", padx=28, pady=(16, 0))
    ttk.Button(root, text="Sobre o Face Recognition", command=lambda: about(root)).pack(anchor="w", padx=28, pady=8)
    root.mainloop()
    if choice is None:
        return 0
    code = main(["--operations", "--engine", "lbph"] if choice == "operations" else ["--engine", choice])
    if code:
        error_root = tk.Tk()
        error_root.withdraw()
        try:
            messagebox.showerror("Face Recognition Studio", "Não foi possível abrir o modo selecionado. Verifique as dependências e consulte o LEIA-ME.", parent=error_root)
        finally:
            error_root.destroy()
    return code


if __name__ == "__main__":
    raise SystemExit(launch())
