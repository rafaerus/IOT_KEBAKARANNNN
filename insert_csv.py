import sqlite3
import pandas as pd

# BACA CSV PAKAI PEMISAH ;
df = pd.read_csv("sensor_log_dummy_labeled.csv", delimiter=";")

conn = sqlite3.connect("iot.db")

df.to_sql("sensor_log", conn, if_exists="append", index=False)

conn.close()

print("Import CSV sukses!")
