"""Presentation-only Tk/ttk styling for the presence ledger."""
from tkinter import ttk

PAPER = "#f3efe4"
SURFACE = "#fffaf0"
INK = "#25352d"
MUTED = "#536158"
GREEN = "#365d47"
LINE = "#b9c0ac"
OCHRE = "#b4843c"


def apply_ledger_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.option_add("*Font", ("Arial", 10))
    style.configure(".", font=("Arial", 10), foreground=INK, background=SURFACE)
    style.configure("TFrame", background=SURFACE)
    style.configure("TLabel", background=SURFACE, foreground=INK)
    style.configure("TButton", background="#fffdf6", foreground=INK,
                    bordercolor="#7d8b7c", relief="flat", padding=(9, 7))
    style.map("TButton", background=[("disabled", "#e1e3d9"), ("pressed", "#d9e4d4"), ("active", "#e5e9dd")],
              foreground=[("disabled", "#536158")])
    style.configure("Accent.TButton", background=GREEN, foreground="white", bordercolor=GREEN)
    style.map("Accent.TButton", background=[("disabled", "#64766a"), ("pressed", "#254733"), ("active", "#254733")],
              foreground=[("disabled", "white")])
    style.configure("TEntry", fieldbackground="#fffdf6", bordercolor="#7d8b7c",
                    foreground=INK, padding=4)
    style.configure("TCheckbutton", background=SURFACE, foreground=INK)
    style.map("TCheckbutton", background=[("active", "#e5e9dd")])
    style.configure("TNotebook", background=PAPER, bordercolor=LINE, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background="#e5e9dd", foreground=INK, padding=(16, 9), bordercolor=LINE)
    style.map("TNotebook.Tab", background=[("selected", GREEN), ("active", "#d5e2d2")],
              foreground=[("selected", "white")])
    style.configure("Treeview", background="#fffdf6", fieldbackground="#fffdf6", foreground=INK,
                    bordercolor=LINE, rowheight=28)
    style.configure("Treeview.Heading", background="#e5e9dd", foreground=INK,
                    font=("Arial", 10, "bold"), padding=6)
    style.map("Treeview", background=[("selected", GREEN)], foreground=[("selected", "white")])
    style.configure("TSeparator", background=LINE)
    return style
