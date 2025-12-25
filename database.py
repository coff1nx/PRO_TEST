import sqlite3

class Database:
    def __init__(self, db_name="kindergarten.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()
        self.repair_database() # Авто-исправление структуры

    def create_tables(self):
        # Таблица групп
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL
            )
        """)

        # Таблица детей
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Children (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fio TEXT NOT NULL,
                group_id INTEGER,
                active INTEGER DEFAULT 1,
                FOREIGN KEY (group_id) REFERENCES Groups (id)
            )
        """)

        # Таблица посещаемости
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                child_id INTEGER,
                date TEXT,
                present INTEGER,
                FOREIGN KEY (child_id) REFERENCES Children (id),
                UNIQUE(child_id, date)
            )
        """)

        # Таблица оплат (С колонкой category!)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                child_id INTEGER,
                amount REAL,
                category TEXT, 
                payment_date TEXT,
                comment TEXT,
                FOREIGN KEY (child_id) REFERENCES Children (id)
            )
        """)

        # Таблица настроек (для цен)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        # Установка цен по умолчанию (если их еще нет)
        self.cursor.execute("INSERT OR IGNORE INTO Settings (key, value) VALUES ('day_cost', '100')")
        self.cursor.execute("INSERT OR IGNORE INTO Settings (key, value) VALUES ('food_cost', '150')")
        
        self.conn.commit()

    def repair_database(self):
        """Метод для автоматического добавления недостающих колонок без удаления данных"""
        try:
            # Проверяем наличие колонки category в Payments
            self.cursor.execute("SELECT category FROM Payments LIMIT 1")
        except sqlite3.OperationalError:
            # Если колонки нет - добавляем её
            print("Обновление базы: Добавление колонки category в Payments...")
            self.cursor.execute("ALTER TABLE Payments ADD COLUMN category TEXT DEFAULT 'Посещение'")
            self.conn.commit()

    def get_setting(self, key, default='0'):
        """Получить значение настройки (например, цену)"""
        self.cursor.execute("SELECT value FROM Settings WHERE key=?", (key,))
        res = self.cursor.fetchone()
        return res[0] if res else default

    def set_setting(self, key, value):
        """Сохранить значение настройки"""
        self.cursor.execute("""
            INSERT OR REPLACE INTO Settings (key, value) VALUES (?, ?)
        """, (key, str(value)))
        self.conn.commit()

    def close(self):
        self.conn.close()