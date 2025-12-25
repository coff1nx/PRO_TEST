import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import shutil
import os

class SettingsTab(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.setup_ui()

    def setup_ui(self):
        # Секция 1: Общие настройки
        price_frame = ttk.LabelFrame(self, text="Финансы", padding=10)
        price_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(price_frame, text="Стоимость одного дня (сом):").pack(side=tk.LEFT, padx=5)
        self.cost_entry = ttk.Entry(price_frame, width=10)
        self.cost_entry.insert(0, self.db.get_setting('day_cost', '100'))
        self.cost_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(price_frame, text="Сохранить", command=self.save_price).pack(side=tk.LEFT, padx=10)

        # Секция 2: Группы
        group_frame = ttk.LabelFrame(self, text="Управление группами", padding=10)
        group_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Список групп
        self.group_tree = ttk.Treeview(group_frame, columns=("id", "name", "cap"), show="headings", height=5)
        self.group_tree.heading("id", text="ID")
        self.group_tree.heading("name", text="Название группы")
        self.group_tree.heading("cap", text="Вместимость")
        self.group_tree.pack(fill="x", pady=5)
        self.load_groups()

        # Поля для новой группы
        controls = ttk.Frame(group_frame)
        controls.pack(fill="x")
        
        ttk.Label(controls, text="Название:").pack(side=tk.LEFT)
        self.gn_entry = ttk.Entry(controls)
        self.gn_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(controls, text="Добавить группу", command=self.add_group).pack(side=tk.LEFT, padx=5)

        # Секция 3: Система
        sys_frame = ttk.LabelFrame(self, text="Система и Бэкап", padding=10)
        sys_frame.pack(fill="x", padx=10, pady=5)

        ttk.Button(sys_frame, text="Создать резервную копию базы (Backup)", 
                   command=self.make_backup).pack(side=tk.LEFT, padx=5)

    def save_price(self):
        new_cost = self.cost_entry.get()
        if new_cost.isdigit():
            self.db.set_setting('day_cost', new_cost)
            messagebox.showinfo("Успех", "Стоимость дня обновлена!")
        else:
            messagebox.showerror("Ошибка", "Введите число")

    def load_groups(self):
        for i in self.group_tree.get_children(): self.group_tree.delete(i)
        self.db.cursor.execute("SELECT id, name, capacity FROM Groups")
        for row in self.db.cursor.fetchall():
            self.group_tree.insert("", tk.END, values=row)

    def add_group(self):
        name = self.gn_entry.get().strip()
        if name:
            try:
                self.db.cursor.execute("INSERT INTO Groups (name) VALUES (?)", (name,))
                self.db.conn.commit()
                self.load_groups()
                self.gn_entry.delete(0, tk.END)
            except:
                messagebox.showerror("Ошибка", "Такая группа уже есть")

    def make_backup(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".db", 
                                                initialfile="backup_kindergarten.db")
        if file_path:
            try:
                shutil.copy2("kindergarten.db", file_path)
                messagebox.showinfo("Успех", "Резервная копия создана!")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось скопировать файл: {e}")