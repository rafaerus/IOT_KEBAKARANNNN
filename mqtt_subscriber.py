import paho.mqtt.client as mqtt
import sqlite3
import json
from datetime import datetime

# Konfigurasi MQTT
MQTT_BROKER = "broker.emqx.io"  # Sesuaikan dengan broker Anda
MQTT_PORT = 1883
MQTT_TOPIC = "kebakaran/sensor"
MQTT_USERNAME = ""  # Isi jika ada
MQTT_PASSWORD = ""  # Isi jika ada

# Konfigurasi Database
DB_PATH = "iot.db"

def init_database():
    """Inisialisasi database dan tabel"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sensor_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            temperature REAL,
            mq9 INTEGER,
            flame INTEGER,
            humidity REAL
        )
    ''')
    conn.commit()
    conn.close()
    print("✅ Database initialized")

def save_to_database(data):
    """Simpan data sensor ke database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Insert dengan timestamp eksplisit
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            INSERT INTO sensor_log (waktu, mq2, flame, temperature, humidity)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            timestamp,
            data.get('mq9'),
            data.get('flame'),
            data.get('temperature'),
            data.get('humidity')
        ))
        
        conn.commit()
        conn.close()
        print(f"✅ Data saved [{timestamp}]: Temp={data.get('temperature')}°C, MQ9={data.get('mq9')}, Flame={data.get('flame')}, Humidity={data.get('humidity')}%")
    except Exception as e:
        print(f"❌ Error saving to database: {e}")

def on_connect(client, userdata, flags, rc):
    """Callback ketika berhasil connect ke broker"""
    if rc == 0:
        print("✅ Connected to MQTT Broker!")
        client.subscribe(MQTT_TOPIC)
        print(f"📡 Subscribed to topic: {MQTT_TOPIC}")
    else:
        print(f"❌ Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    """Callback ketika menerima message dari MQTT"""
    try:
        # Parse JSON payload
        payload = json.loads(msg.payload.decode())
        print(f"\n📩 Received: {payload}")
        
        # Simpan ke database
        save_to_database(payload)
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error: {e}")
    except Exception as e:
        print(f"❌ Error processing message: {e}")

def on_disconnect(client, userdata, rc):
    """Callback ketika disconnect dari broker"""
    if rc != 0:
        print(f"⚠️ Unexpected disconnection. Return code: {rc}")
        print("🔄 Attempting to reconnect...")

def main():
    # Inisialisasi database
    init_database()
    
    # Setup MQTT Client
    client = mqtt.Client()
    
    # Set username & password jika diperlukan
    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    
    # Set callbacks
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    
    # Connect ke broker
    print(f"🔌 Connecting to MQTT Broker: {MQTT_BROKER}:{MQTT_PORT}")
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        
        # Loop forever untuk menerima message
        print("🎧 Listening for messages... (Press Ctrl+C to stop)")
        client.loop_forever()
        
    except KeyboardInterrupt:
        print("\n⏹️ Stopping MQTT subscriber...")
        client.disconnect()
    except Exception as e:
        print(f"❌ Connection error: {e}")

if __name__ == "__main__":
    main()