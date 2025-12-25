import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from tkcalendar import Calendar  # pip install tkcalendar

class PaymentsTab(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        # Проверка и добавление колонки group_id для объединения платежей
        self.init_database_updates()
        self.setup_ui()
        self.load_all_payments()

    def init_database_updates(self):
        """Добавляет колонку group_id, если её нет в старой базе"""
        try:
            self.db.cursor.execute("ALTER TABLE Payments ADD COLUMN group_id TEXT")
            self.db.conn.commit()
        except:
            pass

    def setup_ui(self):
        # Основной разделитель (Лево/Право)
        self.paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(expand=True, fill="both")

        # ================= ЛЕВАЯ ПАНЕЛЬ (УПРАВЛЕНИЕ) =================
        left_container = ttk.Frame(self.paned, padding=10)
        self.paned.add(left_container, weight=1)

        # Календарь
        cal_frame = ttk.LabelFrame(left_container, text=" 📅 Дата оплаты ", padding=5)
        cal_frame.pack(fill=tk.X, pady=5)
        self.cal = Calendar(cal_frame, selectmode='day', locale='ru_RU', date_pattern='dd.mm.yyyy')
        self.cal.pack(fill=tk.X)

        # Ребенок
        child_frame = ttk.LabelFrame(left_container, text=" 👤 Ребенок ", padding=10)
        child_frame.pack(fill=tk.X, pady=5)
        
        self.child_var = tk.StringVar()
        self.child_cb = ttk.Combobox(child_frame, textvariable=self.child_var, state="readonly", font=("Arial", 11))
        self.refresh_child_list()
        self.child_cb.pack(fill=tk.X, pady=5)
        self.child_cb.bind("<<ComboboxSelected>>", self.update_child_stats)

        # Баланс
        self.stats_frame = ttk.LabelFrame(left_container, text=" 📊 Баланс текущего месяца ", padding=10)
        self.stats_frame.pack(fill=tk.X, pady=5)

        self.lbl_bill = ttk.Label(self.stats_frame, text="Начислено: 0 сом")
        self.lbl_bill.pack(anchor=tk.W)
        self.lbl_paid = ttk.Label(self.stats_frame, text="Оплачено всего: 0 сом")
        self.lbl_paid.pack(anchor=tk.W)
        self.lbl_debt = ttk.Label(self.stats_frame, text="Выберите ребенка...", font=("Arial", 12, "bold"))
        self.lbl_debt.pack(anchor=tk.W, pady=5)

        # Ввод денег
        input_frame = ttk.LabelFrame(left_container, text=" 💰 Внести оплату ", padding=10)
        input_frame.pack(fill=tk.X, pady=5)

        ttk.Label(input_frame, text="За посещение (садик):").pack(anchor=tk.W)
        self.ent_visit = ttk.Entry(input_frame, font=("Arial", 11))
        self.ent_visit.pack(fill=tk.X, pady=2)

        ttk.Label(input_frame, text="За питание:").pack(anchor=tk.W)
        self.ent_food = ttk.Entry(input_frame, font=("Arial", 11))
        self.ent_food.pack(fill=tk.X, pady=2)

        ttk.Label(input_frame, text="Комментарий:").pack(anchor=tk.W)
        self.ent_comm = ttk.Entry(input_frame, font=("Arial", 11))
        self.ent_comm.pack(fill=tk.X, pady=2)

        ttk.Button(input_frame, text="✅ СОХРАНИТЬ", command=self.save_payment).pack(fill=tk.X, pady=10)


        # ================= ПРАВАЯ ПАНЕЛЬ (ЖУРНАЛ) =================
        right_container = ttk.Frame(self.paned, padding=10)
        self.paned.add(right_container, weight=3)

        ttk.Label(right_container, text="📜 ЖУРНАЛ ОПЛАТ", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)

        cols = ("date", "fio", "cat", "sum", "comm")
        self.tree = ttk.Treeview(right_container, columns=cols, show="headings")
        
        self.tree.heading("date", text="Дата")
        self.tree.heading("fio", text="ФИО Ребенка")
        self.tree.heading("cat", text="Тип оплаты")
        self.tree.heading("sum", text="Сумма (сом)")
        self.tree.heading("comm", text="Комментарий")

        self.tree.column("date", width=100, anchor=tk.CENTER)
        self.tree.column("fio", width=220)
        self.tree.column("cat", width=180)
        self.tree.column("sum", width=100, anchor=tk.E)
        
        self.tree.pack(expand=True, fill="both")

        ttk.Button(right_container, text="🗑 Удалить выбранный платеж", command=self.delete_payment).pack(anchor=tk.E, pady=5)

    def refresh_child_list(self):
        self.db.cursor.execute("SELECT fio FROM Children WHERE active=1 ORDER BY fio ASC")
        self.child_cb['values'] = [r[0] for r in self.db.cursor.fetchall()]

    def update_child_stats(self, event=None):
        fio = self.child_var.get()
        if not fio: return
        self.db.cursor.execute("SELECT id FROM Children WHERE fio=?", (fio,))
        child_id = self.db.cursor.fetchone()[0]
        month = datetime.now().strftime(".%m.%Y")
        
        # Начисления
        self.db.cursor.execute("SELECT COUNT(*) FROM Attendance WHERE child_id=? AND date LIKE ? AND present=1", (child_id, f"%{month}"))
        days = self.db.cursor.fetchone()[0]
        cost_v = int(self.db.get_setting('day_cost', '100'))
        cost_f = int(self.db.get_setting('food_cost', '150'))
        total_need = days * (cost_v + cost_f)

        # Оплаты
        self.db.cursor.execute("SELECT SUM(amount) FROM Payments WHERE child_id=? AND payment_date LIKE ?", (child_id, f"%{month}"))
        total_paid = self.db.cursor.fetchone()[0] or 0
        balance = total_paid - total_need
        
        self.lbl_bill.config(text=f"Начислено (за {days} дн.): {total_need} сом")
        self.lbl_paid.config(text=f"Оплачено всего: {total_paid} сом")

        if balance < 0:
            self.lbl_debt.config(text=f"🔴 Задолженность: {abs(balance)} сом", foreground="red")
        elif balance > 0:
            self.lbl_debt.config(text=f"🟢 Переплата: {balance} сом", foreground="green")
        else:
            self.lbl_debt.config(text="🟢 Оплачено полностью", foreground="green")

    def save_payment(self):
        fio = self.child_var.get()
        if not fio:
            messagebox.showwarning("Внимание", "Выберите ребенка!")
            return
        
        try:
            v_sum = float(self.ent_visit.get() or 0)
            f_sum = float(self.ent_food.get() or 0)
            if v_sum == 0 and f_sum == 0: return

            self.db.cursor.execute("SELECT id FROM Children WHERE fio=?", (fio,))
            c_id = self.db.cursor.fetchone()[0]
            
            # Группировка: создаем уникальный ID для этой связки (таймстамп)
            g_id = datetime.now().strftime("%Y%m%d%H%M%S")

            if v_sum > 0:
                self.db.cursor.execute("INSERT INTO Payments (child_id, amount, category, payment_date, comment, group_id) VALUES (?,?,?,?,?,?)",
                                       (c_id, v_sum, "Посещение", self.cal.get_date(), self.ent_comm.get(), g_id))
            if f_sum > 0:
                self.db.cursor.execute("INSERT INTO Payments (child_id, amount, category, payment_date, comment, group_id) VALUES (?,?,?,?,?,?)",
                                       (c_id, f_sum, "Питание", self.cal.get_date(), self.ent_comm.get(), g_id))
            
            self.db.conn.commit()
            self.load_all_payments()
            self.update_child_stats()
            self.ent_visit.delete(0, tk.END); self.ent_food.delete(0, tk.END); self.ent_comm.delete(0, tk.END)
        except:
            messagebox.showerror("Ошибка", "Введите числа в поля суммы!")

    def load_all_payments(self):
        """Загрузка с объединением записей по group_id"""
        for i in self.tree.get_children(): self.tree.delete(i)
        
        # SQL группирует записи: Садик + Питание = одна строка
        query = """
            SELECT p.payment_date, c.fio, 
            GROUP_CONCAT(p.category, ' + ') as types, 
            SUM(p.amount) as total, 
            p.comment, p.group_id
            FROM Payments p JOIN Children c ON p.child_id = c.id 
            GROUP BY p.group_id, p.payment_date, c.fio
            ORDER BY p.id DESC
        """
        self.db.cursor.execute(query)
        for row in self.db.cursor.fetchall():
            # row[5] это наш group_id, кладем его в тег для удаления
            self.tree.insert("", tk.END, values=row[:5], tags=(row[5],))

    def delete_payment(self):
        sel = self.tree.selection()
        if not sel: return
        if messagebox.askyesno("Удаление", "Удалить эту запись об оплате?"):
            g_id = self.tree.item(sel[0], 'tags')[0]
            # Удаляем сразу все платежи этой группы (и еду, и садик)
            self.db.cursor.execute("DELETE FROM Payments WHERE group_id=?", (g_id,))
            self.db.conn.commit()
            self.load_all_payments()
            self.update_child_stats()