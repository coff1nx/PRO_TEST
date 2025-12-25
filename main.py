import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
import shutil
import os
import requests
import uuid  # Библиотека для получения ID железа
from datetime import datetime
from database import Database

# Импортируем вкладки (убедись, что они лежат в папке tabs рядом с этим файлом)
try:
    from tabs.attendance import AttendanceTab
    from tabs.children import ChildrenTab
    from tabs.payments import PaymentsTab
    from tabs.reports import ReportsTab
except ImportError as e:
    print(f"Ошибка при загрузке вкладок: {e}")

# ==========================================================
# === КОНФИГУРАЦИЯ ГАРАНТА И БЕЗОПАСНОСТИ ===
# ==========================================================
# Твоя секретная ссылка на GitHub Gist со списком разрешенных HWID
LICENSE_URL = "https://gist.githubusercontent.com/coff1nx/85c4f23e5cad39d42a973256baddb1ac/raw/d7f7fed9f67ac4ea64579b3fe4c7de5843376511/hwids.txt"

TELEGRAM_TOKEN = "7897994450:AAHD3cyL7PfHG_VyNiSeFsxZ1CGz-7AqUWA"
TELEGRAM_CHAT_ID = "5771185848"
BACKUP_TIME = "15:28"  # Время ежедневного отчета в ТГ
# ==========================================================

# Инициализируем базу данных
db = Database()

# ПРОВЕРКА: Создаем таблицу пользователей, если её нет в базе
db.cursor.execute("""
    CREATE TABLE IF NOT EXISTS Users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        login TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
""")
# Создаем админа по умолчанию (логин: admin, пароль: 123)
db.cursor.execute("SELECT COUNT(*) FROM Users")
if db.cursor.fetchone()[0] == 0:
    db.cursor.execute("INSERT INTO Users (login, password, role) VALUES ('admin', '123', 'admin')")
db.conn.commit()

def check_license_online(my_hwid):
    """Функция проверки HWID через GitHub Gist"""
    try:
        # Указываем заголовки, чтобы запрос не блокировался
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(LICENSE_URL, headers=headers, timeout=10)
        if response.status_code == 200:
            # Получаем список ID, очищая каждую строку
            allowed_hwids = [line.strip() for line in response.text.split('\n') if line.strip()]
            return my_hwid in allowed_hwids
    except Exception as e:
        print(f"Ошибка сети при проверке лицензии: {e}")
        return False
    return False

def send_backup_to_telegram(custom_caption="Автоматическое сохранение"):
    """Функция отправки базы в Telegram"""
    db_file = "kindergarten.db"
    if not os.path.exists(db_file): return
    timestamp = datetime.now().strftime('%d.%m.%Y_%H:%M')
    backup_name = f"Backup_{datetime.now().strftime('%d_%m_%Y')}.db"
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendDocument"
    try:
        with open(db_file, "rb") as f:
            files = {"document": (backup_name, f)}
            data = {"chat_id": TELEGRAM_CHAT_ID, "caption": f"🚀 {custom_caption}\n📅 Время: {timestamp}"}
            requests.post(url, data=data, files=files, timeout=30)
    except: pass

def backup_scheduler_loop(hwid_info):
    """Фоновый поток для авто-бэкапа"""
    while True:
        now = datetime.now().strftime("%H:%M")
        if now == BACKUP_TIME:
            try:
                if not os.path.exists("backups"): os.makedirs("backups")
                shutil.copy("kindergarten.db", f"backups/auto_db_{datetime.now().strftime('%d_%m')}.db")
            except: pass
            send_backup_to_telegram(f"Ежедневный бэкап (ID: {hwid_info})")
            time.sleep(61)
        time.sleep(30)

class KindergartenApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("МЧББУ №1 «Барчын» - Система управления")
        self.geometry("1150x750")
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        
        # 1. ПОЛУЧАЕМ ID ЖЕЛЕЗА
        self.hwid = str(uuid.getnode())
        
        # 2. ПРОВЕРЯЕМ ЛИЦЕНЗИЮ В ОБЛАКЕ
        self.is_licensed = check_license_online(self.hwid)
        
        if not self.is_licensed:
            self.show_blocked_screen()
        else:
            # Если всё ок, запускаем бэкапы и окно входа
            threading.Thread(target=backup_scheduler_loop, args=(self.hwid,), daemon=True).start()
            self.show_login()

    def show_blocked_screen(self):
        """Экран блокировки для неактивированных копий"""
        self.block_frame = ttk.Frame(self)
        self.block_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        ttk.Label(self.block_frame, text="🛑 ДОСТУП ЗАБЛОКИРОВАН", font=("Arial", 16, "bold"), foreground="red").pack(pady=10)
        ttk.Label(self.block_frame, text="Эта копия программы не активирована.", font=("Arial", 11)).pack()
        
        info_box = ttk.LabelFrame(self.block_frame, text=" Передайте этот ID разработчику ", padding=15)
        info_box.pack(pady=20)
        
        self.id_ent = ttk.Entry(info_box, font=("Courier", 12, "bold"), width=30, justify="center")
        self.id_ent.insert(0, self.hwid)
        self.id_ent.config(state="readonly")
        self.id_ent.pack()
        
        ttk.Label(self.block_frame, text="После активации перезапустите программу", foreground="gray").pack()
        ttk.Button(self.block_frame, text="Закрыть", command=self.destroy).pack(pady=10)
        
        # Тихий сигнал тебе в ТГ о попытке несанкционированного входа
        threading.Thread(target=lambda: requests.get(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage?chat_id={TELEGRAM_CHAT_ID}&text=⚠ Попытка входа с левого устройства!\nID: {self.hwid}"), daemon=True).start()

    def show_login(self):
        """Экран входа по учетным записям"""
        self.login_frame = ttk.Frame(self)
        self.login_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        ttk.Label(self.login_frame, text="ВХОД В СИСТЕМУ", font=("Arial", 14, "bold")).pack(pady=15)
        
        ttk.Label(self.login_frame, text="Логин:").pack(anchor="w")
        self.user_ent = ttk.Entry(self.login_frame, font=("Arial", 11))
        self.user_ent.pack(fill="x", pady=5)
        self.user_ent.focus()

        ttk.Label(self.login_frame, text="Пароль:").pack(anchor="w")
        self.pass_ent = ttk.Entry(self.login_frame, show="*", font=("Arial", 11))
        self.pass_ent.pack(fill="x", pady=5)
        
        self.pass_ent.bind("<Return>", lambda e: self.login())
        ttk.Button(self.login_frame, text="Войти", command=self.login).pack(pady=20)

    def login(self):
        u, p = self.user_ent.get(), self.pass_ent.get()
        db.cursor.execute("SELECT role FROM Users WHERE login=? AND password=?", (u, p))
        res = db.cursor.fetchone()
        
        if res:
            self.user_role = res[0]
            self.login_frame.destroy()
            self.setup_main_interface()
            # Тихий бэкап при входе
            threading.Thread(target=send_backup_to_telegram, args=(f"Вход в систему: {u}",), daemon=True).start()
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль!")

    def setup_main_interface(self):
        """Создание основного интерфейса с вкладками"""
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill="both")

        self.tab_children = ChildrenTab(self.notebook, db)
        self.tab_attendance = AttendanceTab(self.notebook, db)
        self.tab_payments = PaymentsTab(self.notebook, db)
        self.tab_reports = ReportsTab(self.notebook, db)
        self.tab_settings = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_children, text=" 👥 Дети ")
        self.notebook.add(self.tab_attendance, text=" ✅ Посещаемость ")
        self.notebook.add(self.tab_payments, text=" 💰 Оплата ")
        self.notebook.add(self.tab_reports, text=" 📊 Отчеты ")
        self.notebook.add(self.tab_settings, text=" ⚙️ Настройки ")

        self.setup_settings_ui()

    def setup_settings_ui(self):
        """Интерфейс вкладки настроек"""
        container = ttk.Frame(self.tab_settings, padding=20)
        container.pack(fill=tk.BOTH)

        # ФИНАНСОВЫЕ ПАРАМЕТРЫ
        ttk.Label(container, text="ФИНАНСОВЫЕ ПАРАМЕТРЫ", font=("Arial", 11, "bold")).pack(anchor="w", pady=5)
        f_frame = ttk.Frame(container); f_frame.pack(fill="x")
        
        ttk.Label(f_frame, text="Посещение:").grid(row=0, column=0)
        self.v_price = ttk.Entry(f_frame, width=10); self.v_price.grid(row=0, column=1, padx=5)
        self.v_price.insert(0, db.get_setting('day_cost', '100'))

        ttk.Label(f_frame, text="Питание:").grid(row=0, column=2)
        self.f_price = ttk.Entry(f_frame, width=10); self.f_price.grid(row=0, column=3, padx=5)
        self.f_price.insert(0, db.get_setting('food_cost', '150'))

        ttk.Button(container, text="💾 Сохранить цены", command=self.save_conf).pack(pady=5)
        
        ttk.Separator(container).pack(fill="x", pady=15)

        # РЕЗЕРВНОЕ КОПИРОВАНИЕ
        ttk.Label(container, text="РЕЗЕРВНОЕ КОПИРОВАНИЕ", font=("Arial", 11, "bold")).pack(anchor="w", pady=5)
        ttk.Button(container, text="📤 Экспорт + Telegram", command=self.manual_export).pack(fill="x", pady=2)
        ttk.Button(container, text="📥 Импорт базы", command=self.manual_import).pack(fill="x", pady=2)

        # УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ (только для админа)
        if self.user_role == 'admin':
            ttk.Separator(container).pack(fill="x", pady=15)
            ttk.Label(container, text="НОВЫЙ ПОЛЬЗОВАТЕЛЬ", font=("Arial", 11, "bold")).pack(anchor="w", pady=5)
            u_frame = ttk.Frame(container); u_frame.pack(fill="x")
            
            ttk.Label(u_frame, text="Логин:").pack(side="left")
            self.new_u = ttk.Entry(u_frame); self.new_u.pack(side="left", padx=5)
            
            ttk.Label(u_frame, text="Пароль:").pack(side="left")
            self.new_p = ttk.Entry(u_frame, show="*"); self.new_p.pack(side="left", padx=5)
            
            ttk.Button(container, text="Добавить сотрудника", command=self.add_user).pack(pady=5)

    def add_user(self):
        """Добавление нового сотрудника в базу"""
        login = self.new_u.get()
        password = self.new_p.get()
        if login and password:
            try:
                db.cursor.execute("INSERT INTO Users (login, password, role) VALUES (?, ?, 'user')", 
                                  (login, password))
                db.conn.commit()
                messagebox.showinfo("Успех", "Пользователь создан!")
                self.new_u.delete(0, tk.END)
                self.new_p.delete(0, tk.END)
            except:
                messagebox.showerror("Ошибка", "Логин уже занят!")
        else:
            messagebox.showwarning("Внимание", "Заполните все поля!")

    def save_conf(self):
        """Сохранение цен в базу данных"""
        db.set_setting('day_cost', self.v_price.get())
        db.set_setting('food_cost', self.f_price.get())
        messagebox.showinfo("Успех", "Цены сохранены!")

    def manual_export(self):
        """Ручной экспорт базы данных"""
        path = filedialog.asksaveasfilename(defaultextension=".db", initialfile="backup_manual.db")
        if path:
            shutil.copy("kindergarten.db", path)
            threading.Thread(target=send_backup_to_telegram, args=("Ручной экспорт",), daemon=True).start()
            messagebox.showinfo("Успех", "База сохранена локально и отправлена в Telegram!")

    def manual_import(self):
        """Импорт базы данных из файла"""
        if messagebox.askyesno("Внимание", "Это удалит все текущие данные! Вы уверены?"):
            path = filedialog.askopenfilename(filetypes=[("Database files", "*.db")])
            if path:
                db.conn.close()
                shutil.copy(path, "kindergarten.db")
                messagebox.showinfo("Готово", "База заменена. Программа будет закрыта для обновления данных.")
                self.destroy()

if __name__ == "__main__":
    app = KindergartenApp()
    app.mainloop()