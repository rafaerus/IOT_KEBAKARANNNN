import sqlite3

conn = sqlite3.connect("iot.db")
cur = conn.cursor()

# Cek struktur tabel saat ini
cur.execute("PRAGMA table_info(sensor_log)")
columns = cur.fetchall()
print("Struktur tabel saat ini:")
for col in columns:
    print(col)

# SQLite tidak support ALTER COLUMN, jadi harus buat tabel baru
cur.execute("""
CREATE TABLE sensor_log_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mq2 INTEGER,
    flame INTEGER,
    temperature REAL,
    humidity REAL,
    waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status INTEGER
)
""")

# Copy data lama ke tabel baru
cur.execute("""
INSERT INTO sensor_log_new (id, mq2, flame, temperature, humidity, waktu, status)
SELECT id, mq2, flame, temperature, humidity, waktu, status FROM sensor_log
""")

# Hapus tabel lama
cur.execute("DROP TABLE sensor_log")

# Rename tabel baru
cur.execute("ALTER TABLE sensor_log_new RENAME TO sensor_log")

conn.commit()
conn.close()
print("✅ Database berhasil diupdate dengan timestamp!")