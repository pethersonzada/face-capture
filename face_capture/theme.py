"""Presentation-only Tk/ttk styling for the presence ledger."""
from tkinter import ttk

PAPER = "#f3f1ec"
SURFACE = "#faf8f3"
INK = "#283345"
MUTED = "#505e71"
SLATE = "#53617a"
LINE = "#c4c9d2"
OCHRE = "#a7742d"


def apply_ledger_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.option_add("*Font", ("Arial", 10))
    style.configure(".", font=("Arial", 10), foreground=INK, background=SURFACE)
    style.configure("TFrame", background=SURFACE)
    style.configure("TLabel", background=SURFACE, foreground=INK)
    style.configure("TButton", background="#fffefa", foreground=INK,
                    bordercolor="#7a8496", relief="flat", padding=(9, 7))
    style.map("TButton", background=[("disabled", "#e0e3e9"), ("pressed", "#d7deea"), ("active", "#e8ebf1")],
              foreground=[("disabled", "#505e71")])
    style.configure("Accent.TButton", background=SLATE, foreground="white", bordercolor=SLATE)
    style.map("Accent.TButton", background=[("disabled", "#637086"), ("pressed", "#39465c"), ("active", "#39465c")],
              foreground=[("disabled", "white")])
    style.configure("TEntry", fieldbackground="#fffefa", bordercolor="#7a8496",
                    foreground=INK, padding=4)
    style.configure("TCheckbutton", background=SURFACE, foreground=INK)
    style.map("TCheckbutton", background=[("active", "#e8ebf1")])
    style.configure("TNotebook", background=PAPER, bordercolor=LINE, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background="#e8ebf1", foreground=INK, padding=(16, 9), bordercolor=LINE)
    style.map("TNotebook.Tab", background=[("selected", SLATE), ("active", "#d5ddeb")],
              foreground=[("selected", "white")])
    style.configure("Treeview", background="#fffefa", fieldbackground="#fffefa", foreground=INK,
                    bordercolor=LINE, rowheight=28)
    style.configure("Treeview.Heading", background="#e8ebf1", foreground=INK,
                    font=("Arial", 10, "bold"), padding=6)
    style.map("Treeview", background=[("selected", SLATE)], foreground=[("selected", "white")])
    style.configure("TSeparator", background=LINE)
    return style
