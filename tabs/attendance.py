import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime

class AttendanceTab(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.setup_ui()

    def setup_ui(self):
        # Левая часть: Календарь
        left_panel = ttk.Frame(self, padding=10)
        left_panel.pack(side=tk.LEFT, fill=tk.Y)

        self.cal = Calendar(left_panel, selectmode='day', locale='ru_RU', date_pattern='dd.mm.yyyy')
        self.cal.pack(pady=10)
        self.cal.bind("<<CalendarSelected>>", lambda e: self.load_attendance())

        ttk.Button(left_panel, text="Пришли все", command=lambda: self.mark_all(1)).pack(fill=tk.X, pady=2)
        ttk.Button(left_panel, text="Не пришли все", command=lambda: self.mark_all(0)).pack(fill=tk.X, pady=2)

        # Правая часть: Список с галочками
        self.tree = ttk.Treeview(self, columns=("id", "fio", "status"), show="headings")
        self.tree.heading("id", text="ID")
        self.tree.heading("fio", text="Ф.А.А. (ФИО)")
        self.tree.heading("status", text="Статус (Пришел?)")
        
        self.tree.column("id", width=50)
        self.tree.column("status", width=150, anchor=tk.CENTER)
        self.tree.pack(side=tk.LEFT, expand=True, fill="both", padx=10, pady=10)
        
        # Обработка клика по ячейке статуса
        self.tree.bind("<ButtonRelease-1>", self.toggle_status)
        self.load_attendance()

    def load_attendance(self):
        selected_date = self.cal.get_date()
        for i in self.tree.get_children(): self.tree.delete(i)
        
        self.db.cursor.execute("SELECT id, fio FROM Children WHERE active=1")
        children = self.db.cursor.fetchall()
        
        for c_id, fio in children:
            self.db.cursor.execute("SELECT present FROM Attendance WHERE child_id=? AND date=?", (c_id, selected_date))
            res = self.db.cursor.fetchone()
            
            # Если записи нет или present=0 -> серая иконка
            # Если present=1 -> зеленая иконка
            status_icon = "✔ Пришел" if (res and res[0] == 1) else "✘"
            item = self.tree.insert("", tk.END, values=(c_id, fio, status_icon))
            
            # Раскрашиваем строку для наглядности
            if status_icon == "✔ Пришел":
                self.tree.tag_configure('present', foreground='green')
                self.tree.item(item, tags=('present',))
            else:
                self.tree.tag_configure('absent', foreground='gray')
                self.tree.item(item, tags=('absent',))

    def toggle_status(self, event):
        item_id = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        
        if column == "#3" and item_id: # Если кликнули в колонку статуса
            c_id = self.tree.item(item_id, 'values')[0]
            current_status = self.tree.item(item_id, 'values')[2]
            new_status = 1 if current_status == "✘" else 0
            
            self.save_to_db(c_id, new_status)
            self.load_attendance()

    def save_to_db(self, child_id, status):
        selected_date = self.cal.get_date()
        self.db.cursor.execute("""
            INSERT INTO Attendance (child_id, date, present) 
            VALUES (?, ?, ?) 
            ON CONFLICT(child_id, date) DO UPDATE SET present=excluded.present
        """, (child_id, selected_date, status))
        self.db.conn.commit()

    def mark_all(self, status):
        selected_date = self.cal.get_date()
        self.db.cursor.execute("SELECT id FROM Children WHERE active=1")
        for (c_id,) in self.db.cursor.fetchall():
            self.save_to_db(c_id, status)
        self.load_attendance()