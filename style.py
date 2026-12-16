"""Единый стиль интерфейса «Мир красок»."""
import tkinter as tk
from pathlib import Path

FONT = "Calibri"
BLACK = "#000000"
WHITE = "#FFFFFF"
PALE = "#D2F6E7"
ACCENT = "#70B2AF"
LOW_STOCK = "#ff8080"
BASE = Path(__file__).resolve().parent
ASSETS = BASE / "resources" / "operational"

def configure_window(window):
    window.configure(bg=WHITE)
    try:
        window.iconbitmap(str(ASSETS / "Мир красок.ico"))
    except Exception:
        pass

def style_button(button, primary=False):
    button.configure(font=(FONT, 10), bg=ACCENT if primary else PALE,
                     fg=BLACK, activebackground=ACCENT, activeforeground=BLACK,
                     relief="flat", padx=10, pady=5)

def style_label(label, **kwargs):
    label.configure(font=(FONT, 10), fg=BLACK, bg=WHITE, **kwargs)

def money(value):
    return f"{float(value):.2f} ₽"
