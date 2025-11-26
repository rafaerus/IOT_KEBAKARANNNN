import sqlite3
from datetime import datetime, timedelta
import random

conn = sqlite3.connect("iot.db")
cur = conn.cursor()

## 🔧 LANGKAH 2: SISIPKAN DATA DUMMY BARU (Hanya data sensor mentah)
# Catatan: Rentang MQ2 diatur 150-2500 agar ada data yang melewati threshold 2000
for i in range(10):
    mq2 = random.randint(150, 2500) 
    flame = random.choice([0, 1]) 
    temperature = round(random.uniform(24, 65), 2)
    humidity = round(random.uniform(20, 80), 2)
    waktu = (datetime.now() - timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M:%S")

    # Kolom yang di-INSERT HANYA data mentah
    cur.execute("""
        INSERT INTO sensor_log(mq2, flame, temperature, humidity, waktu)
        VALUES (?, ?, ?, ?, ?)
    """, (mq2, flame, temperature, humidity, waktu))

conn.commit()
conn.close()

print(f"data dummy baru (10 baris) berhasil ditambahkan ke tabel sensor_log.")