import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Side, Font, PatternFill
from datetime import datetime, date
import calendar
from tkcalendar import Calendar  # Не забудь: pip install tkcalendar

class ReportsTab(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.setup_ui()
        self.refresh_report() # Загружаем данные при открытии

    def setup_ui(self):
        # Разделяем экран на фильтры (слева) и таблицу (справа)
        self.paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(expand=True, fill="both")

        # ================= ЛЕВАЯ ПАНЕЛЬ (ФИЛЬТРЫ) =================
        left_container = ttk.Frame(self.paned, padding=10)
        self.paned.add(left_container, weight=1)

        # 1. Календарь
        cal_frame = ttk.LabelFrame(left_container, text=" 📅 Месяц отчета ", padding=5)
        cal_frame.pack(fill=tk.X, pady=5)
        self.cal = Calendar(cal_frame, selectmode='day', locale='ru_RU', date_pattern='dd.mm.yyyy')
        self.cal.pack(fill=tk.X)
        self.cal.bind("<<CalendarSelected>>", lambda e: self.refresh_report())

        # 2. Кнопки действий
        btn_frame = ttk.Frame(left_container, padding=5)
        btn_frame.pack(fill=tk.X, pady=10)

        ttk.Button(btn_frame, text="🔄 Обновить таблицу", 
                   command=self.refresh_report).pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="📥 Экспорт Табеля (Excel)", 
                   command=self.export_to_excel_styled).pack(fill=tk.X, pady=5)

        # Подсказка по цветам
        legend = ttk.LabelFrame(left_container, text=" Легенда ", padding=10)
        legend.pack(fill=tk.X, pady=20)
        ttk.Label(legend, text="🔴 Красный — Долг", foreground="red").pack(anchor=tk.W)
        ttk.Label(legend, text="🟢 Зеленый — Оплачено", foreground="green").pack(anchor=tk.W)

        # ================= ПРАВАЯ ПАНЕЛЬ (ТАБЛИЦА) =================
        right_container = ttk.Frame(self.paned, padding=10)
        self.paned.add(right_container, weight=4)

        self.lbl_title = ttk.Label(right_container, text="Сводный отчет", font=("Arial", 12, "bold"))
        self.lbl_title.pack(anchor=tk.W, pady=5)

        # Сводная таблица
        cols = ("fio", "group", "pres", "absent", "bill", "paid", "rest")
        self.tree = ttk.Treeview(right_container, columns=cols, show="headings")
        
        self.tree.heading("fio", text="Ф.А.А. (Ребенок)")
        self.tree.heading("group", text="Группа")
        self.tree.heading("pres", text="Посещ.")
        self.tree.heading("absent", text="Проп.")
        self.tree.heading("bill", text="Начислено")
        self.tree.heading("paid", text="Оплачено")
        self.tree.heading("rest", text="Остаток")

        self.tree.column("fio", width=200)
        self.tree.column("group", width=100, anchor=tk.CENTER)
        self.tree.column("pres", width=60, anchor=tk.CENTER)
        self.tree.column("absent", width=60, anchor=tk.CENTER)
        self.tree.column("bill", width=90, anchor=tk.E)
        self.tree.column("paid", width=90, anchor=tk.E)
        self.tree.column("rest", width=90, anchor=tk.E)
        
        self.tree.pack(expand=True, fill="both")

        # Теги для раскраски строк
        self.tree.tag_configure('debt', foreground='red')
        self.tree.tag_configure('ok', foreground='green')

    def refresh_report(self):
        """Обновление данных в таблице на основе выбранного в календаре месяца"""
        for i in self.tree.get_children(): self.tree.delete(i)
        
        selected_date = self.cal.selection_get()
        month_str = selected_date.strftime(".%m.%Y")
        self.lbl_title.config(text=f"Сводный отчет за {selected_date.strftime('%B %Y')}")

        # Тарифы из настроек
        cost_v = int(self.db.get_setting('day_cost', '100'))
        cost_f = int(self.db.get_setting('food_cost', '150'))
        day_total = cost_v + cost_f

        # Получаем детей и их группы
        self.db.cursor.execute("""
            SELECT c.id, c.fio, COALESCE(g.name, '---') 
            FROM Children c LEFT JOIN Groups g ON c.group_id = g.id 
            WHERE c.active=1 ORDER BY c.fio ASC
        """)
        children = self.db.cursor.fetchall()

        for c_id, fio, g_name in children:
            # 1. Считаем посещаемость
            self.db.cursor.execute("SELECT present FROM Attendance WHERE child_id=? AND date LIKE ?", (c_id, f"%{month_str}"))
            attendance = [r[0] for r in self.db.cursor.fetchall()]
            pres = attendance.count(1)
            absent = attendance.count(0)
            
            # 2. Финансы
            bill = pres * day_total
            self.db.cursor.execute("SELECT SUM(amount) FROM Payments WHERE child_id=? AND payment_date LIKE ?", (c_id, f"%{month_str}"))
            paid = self.db.cursor.fetchone()[0] or 0
            rest = paid - bill
            
            tag = 'ok' if rest >= 0 else 'debt'
            
            self.tree.insert("", tk.END, values=(
                fio, g_name, pres, absent, 
                f"{bill}", f"{paid}", f"{rest}"
            ), tags=(tag,))

    def export_to_excel_styled(self):
        """ТВОЯ ОРИГИНАЛЬНАЯ ФУНКЦИЯ ЭКСПОРТА (БЕЗ ИЗМЕНЕНИЙ ЛОГИКИ)"""
        # Теперь берем месяц из календаря
        selected_date = self.cal.selection_get()
        target_month_str = selected_date.strftime("%m.%Y")
        m = selected_date.month
        y = selected_date.year

        file_path = filedialog.asksaveasfilename(defaultextension=".xlsx", 
                                                initialfile=f"Табель_{target_month_str}.xlsx")
        if not file_path: return

        # Словарь месяцев для заголовка
        months_kg = {
            1: "январь", 2: "февраль", 3: "март", 4: "апрель",
            5: "май", 6: "июнь", 7: "июль", 8: "август",
            9: "сентябрь", 10: "октябрь", 11: "ноябрь", 12: "декабрь"
        }
        month_name = months_kg.get(m, "")

        wb = Workbook()
        ws = wb.active
        ws.title = "Табель"

        # Стили
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                             top=Side(style='thin'), bottom=Side(style='thin'))
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        bold_font = Font(bold=True)
        weekend_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

        # 1. ЗАГОЛОВОК
        ws.merge_cells('A3:AJ3')
        title_cell = ws['A3']
        full_title = f"№1«Барчын» МЧББУМнин  даярдоо “ В ” тайпасынын ({month_name}) айына карата катышуу тизмеси"
        title_cell.value = full_title
        title_cell.alignment = center_align
        title_cell.font = Font(size=12, bold=True)
        ws.row_dimensions[3].height = 30 

        # 2. Заголовки таблицы (строка 5)
        headers = ['№', 'Ф.А.А.', '1','2','3','4','5','6','7','8','9','10','11','12','13','14','15','16','17','18','19','20','21','22','23','24','25','26','27','28','29','30','31', 'жал', 'келд', 'келб']
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=5, column=col_num, value=header)
            cell.border = thin_border
            cell.alignment = center_align
            cell.font = bold_font

        # 3. Данные детей
        self.db.cursor.execute("SELECT id, fio FROM Children WHERE active=1")
        children = self.db.cursor.fetchall()
        total_children_count = len(children)
        daily_totals = {d: {'present': 0, 'absent': 0} for d in range(1, 32)}

        max_fio_length = 20 
        current_row = 5

        for idx, (c_id, fio) in enumerate(children, 1):
            row_num = 5 + idx
            if len(str(fio)) > max_fio_length: max_fio_length = len(str(fio))
            
            ws.cell(row=row_num, column=1, value=idx).border = thin_border
            ws.cell(row=row_num, column=2, value=fio).border = thin_border
            
            p_count = 0
            a_count = 0
            
            for day in range(1, 32):
                cell = ws.cell(row=row_num, column=day+2)
                cell.border = thin_border
                cell.alignment = center_align

                try:
                    cur_date = date(y, m, day)
                    is_weekend = cur_date.weekday() >= 5
                except ValueError:
                    continue

                if is_weekend:
                    cell.value = "д"
                    cell.fill = weekend_fill
                else:
                    date_str = f"{day:02d}.{target_month_str}"
                    self.db.cursor.execute("SELECT present FROM Attendance WHERE child_id=? AND date=?", (c_id, date_str))
                    res = self.db.cursor.fetchone()
                    
                    if res:
                        if res[0] == 1: 
                            cell.value = "" 
                            p_count += 1
                            daily_totals[day]['present'] += 1
                        else: 
                            cell.value = "н" 
                            a_count += 1
                            daily_totals[day]['absent'] += 1

            ws.cell(row=row_num, column=34, value=p_count + a_count).border = thin_border
            ws.cell(row=row_num, column=35, value=p_count).border = thin_border
            ws.cell(row=row_num, column=36, value=a_count).border = thin_border
            current_row = row_num

        # 4. Вертикальные итоги
        next_row = current_row + 1
        labels = [("Жалпы", total_children_count, 0), ("Келди", None, 1), ("Келбеди", None, 2)]
        
        for text, fixed_val, offset in labels:
            r = next_row + offset
            ws.cell(row=r, column=2, value=text).font = bold_font
            ws.cell(row=r, column=2).border = thin_border
            for d in range(1, 32):
                val = fixed_val if fixed_val is not None else (daily_totals[d]['present'] if offset==1 else daily_totals[d]['absent'])
                try:
                    if date(y, m, d).weekday() >= 5: val = "д"
                except: val = ""
                
                c = ws.cell(row=r, column=d+2, value=val)
                c.border = thin_border
                c.alignment = center_align

        # 5. Блок подписей
        sign_row = next_row + 5
        ws.cell(row=sign_row, column=2, value="Директор: ____________ Н.Т.Бекаева.").font = bold_font
        ws.cell(row=sign_row + 2, column=2, value="Тарбиячы: ____________ А.Калмурзаева").font = bold_font
        ws.cell(row=sign_row + 4, column=2, value="Завхоз: ____________ А.Орозалиев.").font = bold_font

        # 6. НАСТРОЙКА ШИРИНЫ
        ws.column_dimensions['A'].width = 4
        ws.column_dimensions['B'].width = max_fio_length + 2 
        for col in range(3, 34):
            ws.column_dimensions[ws.cell(row=5, column=col).column_letter].width = 3
        for col in range(34, 37):
            ws.column_dimensions[ws.cell(row=5, column=col).column_letter].width = 8

        wb.save(file_path)
        messagebox.showinfo("Успех", f"Табель за {month_name} готов!")