import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = "library.db"


def get_db():
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables and insert initial sample data if empty."""
    conn = get_db()
    cursor = conn.cursor()
   
    #ogrenciler tablosu 

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS desks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            desk_number INTEGER UNIQUE NOT NULL
            
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            desk_id INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (desk_id) REFERENCES desks (id)
        )
    """)

    # students yoksa olustur 
    cursor.execute("SELECT COUNT(*) FROM students")
    if cursor.fetchone()[0] == 0:
        sample_students = [
            ("2024001", "Süheyla Nur Yıldız", generate_password_hash("1234")),
            ("2024002", "Ahmet Çelikbaş", generate_password_hash("1234")),
            ("2024003", "Berk Hüseyin Cansev", generate_password_hash("1234")),
        ]
        cursor.executemany(
            "INSERT INTO students (student_no, name, password_hash) VALUES (?, ?, ?)",
            sample_students,
        )

    # Masa tablosu boşsa 1'den 24'e kadar masaları ekle
    cursor.execute("SELECT COUNT(*) FROM desks")
    if cursor.fetchone()[0] == 0:
        desks = []
        for num in range(1, 25):
            zone = "Sessiz Alan" if num <= 12 else "Genel Çalışma Alanı"
            desks.append((num,))
        cursor.executemany(
            "INSERT INTO desks (desk_number) VALUES (?, ?)",
            desks,
        )

    conn.commit()
    conn.close()
