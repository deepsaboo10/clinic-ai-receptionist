import sqlite3

DB_FILE = "clinic.db"
SLOT_TIMES = ["10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
              "16:00", "16:30", "17:00", "17:30"]


def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialty TEXT NOT NULL
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            patient_name TEXT NOT NULL,
            patient_phone TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id),
            UNIQUE (doctor_id, date, time)
        )""")
    count = conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0]
    if count == 0:
        conn.executemany(
            "INSERT INTO doctors (name, specialty) VALUES (?, ?)",
            [("Dr. Anjali Mehta", "Dermatology"),
             ("Dr. Rohan Kulkarni", "General Physician"),
             ("Dr. Priya Nair", "ENT"),
             ("Dr. Sameer Joshi", "Orthopedics"),
             ("Dr. Kavita Rao", "Pediatrics")])
    conn.commit()
    conn.close()
