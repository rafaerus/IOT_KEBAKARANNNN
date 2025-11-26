import sqlite3
import pandas as pd

# AMBANG BATAS BARU
MQ2_THRESHOLD_NEW = 2000 
TEMP_THRESHOLD = 55  # Tetap
FLAME_TRIGGER = 1    # Tetap

# ----------------------
# LOGIKA LEVEL BAHAYA (Disesuaikan untuk MQ2 > 2000)
# ----------------------
def get_danger_level_new(temp, mq2, flame):
    
    # 2 = BAHAYA KRITIS: Api terdeteksi
    if flame == FLAME_TRIGGER: 
        return 2
    
    # 1 = WASPADA: Gas atau Suhu tinggi (Kondisi pra-kritis)
    if mq2 >= MQ2_THRESHOLD_NEW or temp >= TEMP_THRESHOLD:
        return 1 
    
    # 0 = AMAN
    return 0 

# ----------------------
# PROSES UPDATE DATABASE
# ----------------------
conn = sqlite3.connect("iot.db")
df = pd.read_sql_query("SELECT * FROM sensor_log", conn)

# Buat/Update kolom danger_level dengan logika BARU
df["danger_level"] = df.apply(
    lambda row: get_danger_level_new(
        row["temperature"], row["mq2"], row["flame"]
    ),
    axis=1
)

# TULIS KEMBALI KE DB
df.to_sql("sensor_log", conn, if_exists="replace", index=False)
conn.close()

print("Kolom danger_level berhasil diperbarui dengan threshold MQ2 > 2000!")