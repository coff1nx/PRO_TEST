from tkinter import ttk

def apply_styles():
    style = ttk.Style()
    style.theme_use('clam') # Базовая тема для кастомизации

    # Цвета Kompanion Light
    BG_COLOR = "#F0F0F0"
    ACCENT_GREEN = "#27ae60"
    TEXT_DARK = "#1e1e1e"

    style.configure("TFrame", background=BG_COLOR)
    style.configure("TLabel", background=BG_COLOR, foreground=TEXT_DARK, font=("Segoe UI", 10))
    
    # Кнопки
    style.configure("Accent.TButton", background=ACCENT_GREEN, foreground="white", font=("Segoe UI", 10, "bold"))
    style.map("Accent.TButton", background=[('active', '#219150')])

    # Настройка вкладок (Notebook)
    style.configure("TNotebook", background=BG_COLOR)
    style.configure("TNotebook.Tab", padding=[15, 5], font=("Segoe UI", 10))