import sqlite3

conn = sqlite3.connect("iot.db")
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print(cur.fetchall())

cur.execute("SELECT * FROM sensor_log")
print(cur.fetchall())
