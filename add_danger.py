# file: add_danger_column.py
import sqlite3

conn = sqlite3.connect("iot.db")
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE sensor_log ADD COLUMN danger_level INTEGER DEFAULT 0")
    print("Kolom danger_level berhasil ditambahkan.")
except sqlite3.OperationalError:
    print("Kolom danger_level sudah ada.")

conn.commit()
conn.close()
