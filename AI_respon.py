# ai_processor.py
import paho.mqtt.client as mqtt
import json
import joblib 
import pandas as pd
import time

# ======================
# CONFIGURATION
# ======================
MQTT_BROKER = "broker.emqx.io" 
MQTT_PORT = 1883
MQTT_TOPIC_IN = "kebakaran/sensor"      # Topic untuk menerima data
MQTT_TOPIC_OUT = "kebakaran/respon"     # Topic untuk mengirim command (feedback)
MQTT_USERNAME = ""
MQTT_PASSWORD = ""
MODEL_PATH = 'model_danger_level.pkl'
FEATURES = ['temperature', 'mq2', 'flame', 'humidity'] 

# Muat Model AI
try:
    AI_MODEL = joblib.load(MODEL_PATH)
    print("✅ AI Model loaded successfully.")
except FileNotFoundError:
    print(f"❌ Error: Model file '{MODEL_PATH}' not found. Prediction disabled.")
    AI_MODEL = None

# ======================
# FUNGSI PREDETEKSI & LOGIKA FEEDBACK
# ======================
def predict_danger_level(data_dict):
    """Melakukan prediksi pada satu set data sensor. Memetakan mq9 ke mq2."""
    if AI_MODEL is None:
        return 0, "MODEL_ERROR" 

    try:
        # MAPPING KRITIS: Ambil nilai dari 'mq9', gunakan key 'mq2' untuk Model
        mapped_data = {
            'temperature': data_dict.get('temperature'),
            'mq2': data_dict.get('mq9'),  
            'flame': data_dict.get('flame'),
            'humidity': data_dict.get('humidity')
        }
        
        input_data = pd.DataFrame([mapped_data])[FEATURES]
        prediction_result = AI_MODEL.predict(input_data)[0]
        
        if prediction_result == 0:
            return 0, "AMAN"
        elif prediction_result == 1:
            return 1, "WASPADA"
        elif prediction_result == 2:
            return 2, "BAHAYA" # <-- Menggunakan BAHAYA
        else:
            return prediction_result, "UNKNOWN"
    except Exception as e:
        print(f"❌ Prediction error: {e}")
        return 0, "PRED_FAIL"

def get_feedback_command(level_status):
    """Menentukan command yang akan dikirim."""
    command = {
        "status": level_status, 
        "servo": 0,
        "buzzer": 0,
    }
    
    if level_status == "BAHAYA":
        command["servo"] = 1
        command["buzzer"] = 1
    elif level_status == "WASPADA":
        command["servo"] = 1
        
    return command

# ======================
# FUNGSI MQTT CALLBACKS
# ======================
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Connected to MQTT Broker!")
        client.subscribe(MQTT_TOPIC_IN)
        print(f"📡 Subscribed to sensor topic: {MQTT_TOPIC_IN}")
    else:
        print(f"❌ Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        print(f"\n📩 Received for AI: {payload}")
        
        # 1. Lakukan Prediksi AI
        _, status_label = predict_danger_level(payload)
        print(f"🤖 AI Prediction: {status_label}")
        
        # 2. Tentukan dan Kirim Command Feedback
        command = get_feedback_command(status_label) 
        command_json = json.dumps(command)
        
        client.publish(MQTT_TOPIC_OUT, command_json)
        print(f"⬆️ Sent feedback command to {MQTT_TOPIC_OUT}: {command_json}")
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error: {e}")
    except Exception as e:
        print(f"❌ Error processing message: {e}")

def main():
    client = mqtt.Client()
    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    
    client.on_connect = on_connect
    client.on_message = on_message
    
    print(f"🔌 Connecting to MQTT Broker: {MQTT_BROKER}:{MQTT_PORT}")
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        
        print("🎧 Listening for sensor data for AI processing... (Ctrl+C to stop)")
        client.loop_forever()
        
    except KeyboardInterrupt:
        print("\n⏹️ Stopping AI processor...")
        client.disconnect()
    except Exception as e:
        print(f"❌ Connection error: {e}")

if __name__ == "__main__":
    main()