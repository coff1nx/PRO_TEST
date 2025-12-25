import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import pandas as pd

class ChildrenTab(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # --- Поиск по ФИО ---
        top_panel = ttk.Frame(self)
        top_panel.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)
        
        ttk.Label(top_panel, text="Поиск:").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(top_panel)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<KeyRelease>", lambda e: self.search_children())

        # --- Массовое управление группами ---
        group_panel = ttk.LabelFrame(self, text="Назначение группы", padding=10)
        group_panel.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        
        ttk.Label(group_panel, text="Выбрать группу:").pack(side=tk.LEFT, padx=5)
        self.group_cb = ttk.Combobox(group_panel, state="readonly")
        self.refresh_groups() # Загружаем группы из БД
        self.group_cb.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(group_panel, text="Применить ко ВСЕМ детям", command=self.apply_group_to_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(group_panel, text="+ Создать новую группу", command=self.create_new_group).pack(side=tk.LEFT, padx=5)

        # --- Кнопки управления (Правая панель) ---
        btn_panel = ttk.Frame(self)
        btn_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Button(btn_panel, text="📥 Импорт (по №)", command=self.import_smart).pack(fill=tk.X, pady=5)
        ttk.Button(btn_panel, text="➕ Добавить вручную", command=self.add_child_manual).pack(fill=tk.X, pady=5)
        ttk.Button(btn_panel, text="✏️ Редактировать ФИО", command=self.edit_child_fio).pack(fill=tk.X, pady=5)
        ttk.Button(btn_panel, text="❌ Удалить", command=self.delete_child).pack(fill=tk.X, pady=5)

        # --- Таблица ---
        columns = ("id", "fio", "group")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        self.tree.heading("id", text="ID")
        self.tree.heading("fio", text="Ф.А.А. (Фамилия Имя)")
        self.tree.heading("group", text="Группа")
        
        self.tree.column("id", width=50, anchor=tk.CENTER)
        self.tree.column("fio", width=450)
        self.tree.column("group", width=200)
        self.tree.pack(side=tk.LEFT, expand=True, fill="both", padx=10, pady=10)

    def refresh_groups(self):
        """Обновляет список групп в выпадающем меню"""
        self.db.cursor.execute("SELECT id, name FROM Groups")
        self.groups_data = self.db.cursor.fetchall()
        self.group_cb['values'] = [g[1] for g in self.groups_data]

    def create_new_group(self):
        """Создает новую запись группы в БД"""
        name = simpledialog.askstring("Группа", "Введите название группы (напр. 'Даярдоо В'):")
        if name and name.strip():
            self.db.cursor.execute("INSERT INTO Groups (name) VALUES (?)", (name.strip(),))
            self.db.conn.commit()
            self.refresh_groups()
            messagebox.showinfo("Успех", f"Группа '{name}' создана")

    def apply_group_to_all(self):
        """Назначает выбранную группу всем активным детям"""
        idx = self.group_cb.current()
        if idx < 0:
            messagebox.showwarning("Внимание", "Сначала выберите группу в списке!")
            return
        
        group_id = self.groups_data[idx][0]
        if messagebox.askyesno("Действие", "Назначить эту группу ВСЕМ детям в таблице?"):
            self.db.cursor.execute("UPDATE Children SET group_id = ? WHERE active = 1", (group_id,))
            self.db.conn.commit()
            self.load_data()

    def import_smart(self):
        """Импорт: только те строки, где в 1-й колонке стоит число (нумерация)"""
        file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx")])
        if not file_path: return
        
        try:
            # Читаем Excel (skiprows=4 — пропуск шапки табеля)
            df = pd.read_excel(file_path, skiprows=4)
            count = 0
            for _, row in df.iterrows():
                num_val = str(row.iloc[0]).strip() # Колонка №
                fio_val = str(row.iloc[1]).strip() # Колонка ФИО
                
                # Если в колонке № есть число — это ребенок
                if num_val.isdigit() and fio_val != "nan":
                    self.db.cursor.execute("SELECT id FROM Children WHERE fio = ?", (fio_val,))
                    if not self.db.cursor.fetchone():
                        # Группу по умолчанию НЕ ставим (None)
                        self.db.cursor.execute("INSERT INTO Children (fio, group_id) VALUES (?, ?)", 
                                               (fio_val, None))
                        count += 1
            self.db.conn.commit()
            self.load_data()
            messagebox.showinfo("Готово", f"Добавлено детей: {count}.\nТеперь выберите группу и нажмите 'Применить ко всем'.")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось прочитать файл: {e}")

    def load_data(self):
        """Загрузка данных в таблицу"""
        for i in self.tree.get_children(): self.tree.delete(i)
        self.db.cursor.execute("""
            SELECT c.id, c.fio, COALESCE(g.name, '--- Не задана ---') 
            FROM Children c LEFT JOIN Groups g ON c.group_id = g.id 
            WHERE c.active=1 ORDER BY c.fio ASC
        """)
        for row in self.db.cursor.fetchall(): self.tree.insert("", tk.END, values=row)

    def add_child_manual(self):
        """Ручное добавление ФИО"""
        fio = simpledialog.askstring("Добавление", "Введите ФИО ребенка:")
        if fio:
            self.db.cursor.execute("INSERT INTO Children (fio, group_id) VALUES (?, ?)", (fio.strip(), None))
            self.db.conn.commit()
            self.load_data()

    def edit_child_fio(self):
        """Быстрое редактирование ФИО"""
        sel = self.tree.selection()
        if not sel: return
        c_id = self.tree.item(sel[0], 'values')[0]
        old_fio = self.tree.item(sel[0], 'values')[1]
        new_fio = simpledialog.askstring("Редактировать", "Введите новое ФИО:", initialvalue=old_fio)
        if new_fio:
            self.db.cursor.execute("UPDATE Children SET fio = ? WHERE id = ?", (new_fio.strip(), c_id))
            self.db.conn.commit()
            self.load_data()

    def delete_child(self):
        """Удаление ребенка"""
        sel = self.tree.selection()
        if not sel: return
        if messagebox.askyesno("Удаление", "Вы уверены? Это удалит ребенка из всех отчетов."):
            c_id = self.tree.item(sel[0], 'values')[0]
            self.db.cursor.execute("DELETE FROM Children WHERE id = ?", (c_id,))
            self.db.conn.commit()
            self.load_data()

    def search_children(self):
        """Поиск по ФИО в реальном времени"""
        term = f"%{self.search_entry.get()}%"
        for i in self.tree.get_children(): self.tree.delete(i)
        self.db.cursor.execute("""
            SELECT c.id, c.fio, COALESCE(g.name, '--- Не задана ---') 
            FROM Children c LEFT JOIN Groups g ON c.group_id = g.id 
            WHERE c.fio LIKE ? AND c.active=1
            ORDER BY c.fio ASC
        """, (term,))
        for row in self.db.cursor.fetchall(): self.tree.insert("", tk.END, values=row)