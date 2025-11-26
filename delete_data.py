import sqlite3

conn = sqlite3.connect("iot.db")
cur = conn.cursor()

cur.execute("DELETE FROM sensor_log WHERE temperature > 27")
conn.commit()
conn.close()
    
print("Data temperature > 27 berhasil dihapus!")