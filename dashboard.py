import os
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import joblib 
import time 
# --- IMPORT BARU ---
from streamlit_autorefresh import st_autorefresh

# ======================
# LOAD AI MODEL 
# ======================
@st.cache_resource
def load_ai_model(model_path):
    """Muat model Decision Tree dari file .pkl."""
    try:
        model = joblib.load(model_path)
        return model
    except FileNotFoundError:
        st.error(f"Error: File model '{model_path}' tidak ditemukan. Pastikan file ada di direktori yang sama.")
        return None

MODEL_PATH = 'model_danger_level.pkl' 
MODEL = load_ai_model(MODEL_PATH)

# ----------------------
# FUNGSI MAPPING DAN PREDIKSI
# ----------------------

def get_status_label(prediction_result):
    """Mapping hasil prediksi numerik ke label teks (0:AMAN, 1:WASPADA, 2:BAHAYA)."""
    if prediction_result == 0:
        return "AMAN"
    elif prediction_result == 1:
        return "WASPADA"
    elif prediction_result == 2:
        return "BAHAYA"
    else:
        return "UNKNOWN"

def predict_danger_level_massal(data_df: pd.DataFrame, ai_model):
    """Melakukan prediksi untuk seluruh DataFrame dan mengembalikan Series label teks."""
    if ai_model is None or data_df.empty:
        return pd.Series(["MODEL ERROR"] * len(data_df), index=data_df.index)

    FEATURES = ['temperature', 'mq2', 'flame', 'humidity']
    
    try:
        X = data_df[FEATURES]
        predictions = ai_model.predict(X)
        labels = pd.Series(predictions).apply(get_status_label)
        return labels

    except KeyError as e:
        st.error(f"Kolom fitur tidak ditemukan: {e}. Pastikan DB memiliki semua kolom sensor.")
        return pd.Series(["FEATURE ERROR"] * len(data_df), index=data_df.index)

def predict_danger_level_latest(latest_data: pd.Series, ai_model):
    """Fungsi prediksi untuk data terbaru di card KPI."""
    if ai_model is None: return "N/A", "#888888", "black" 
    
    FEATURES = ['temperature', 'mq2', 'flame', 'humidity']
    try:
        current_input = latest_data[FEATURES].to_frame().T
        prediction_result = ai_model.predict(current_input)[0]
    except Exception:
        return "N/A", "#888888", "black"

    # Definisi Warna Latar Belakang dan Warna Teks untuk Card AI 
    if prediction_result == 0:
        return "0: AMAN", "#2ecc71", "white" 
    elif prediction_result == 1:
        return "1: WASPADA", "#f39c12", "white" 
    elif prediction_result == 2:
        return "2: BAHAYA", "#e74c3c", "white" 
    else:
        return "N/A", "#888888", "black"


# ======================
# LOAD DATA DARI DATABASE
# ======================
def load_data():
    conn = sqlite3.connect("iot.db")
    df = pd.read_sql_query("SELECT * FROM sensor_log ORDER BY waktu DESC", conn)
    conn.close()
    return df

# ======================
# KONFIGURASI STREAMLIT
# ======================
st.set_page_config(
    page_title="IoT Kebakaran",
    page_icon="🔥",
    layout="wide"
)

# ======================
# SOLUSI AUTO-REFRESH BARU (Menggunakan Component)
# ======================
# Refresh setiap 2000 milidetik (2 detik)
st_autorefresh(interval=2000, key="data_refresh_trigger")


# ======================
# HEADER BACKGROUND
# ======================
st.markdown("""
<div style='background: linear-gradient(to right, #ff400d, #ffbd66); 
     padding: 30px; 
     border-radius: 18px; 
     margin-bottom: 15px;
     box-shadow: 0px 4px 12px rgba(0,0,0,0.15);'>
  <h1 style='color: white; 
    text-align: center; 
    font-size: 42px; 
    font-weight: 800; 
    margin-left: 40px;'>
    Dashboard IoT Kebakaran 🔥
  </h1>
</div>
""", unsafe_allow_html=True)


placeholder = st.empty()

with placeholder.container():
    df = load_data()
    
    if df.empty:
        st.warning("Belum ada data sensor di database.")
        st.stop() 

    df["waktu"] = pd.to_datetime(df["waktu"], errors="coerce")
    
    # ----------------------
    # PREDIKSI REAL-TIME & MASSAL
    # ----------------------
    if MODEL is not None:
        # 1. Prediksi untuk Card KPI terbaru
        STATUS_TEXT, BG_COLOR, TEXT_COLOR = predict_danger_level_latest(df.iloc[0], MODEL)
        DETAIL_TEXT = f"Level: {STATUS_TEXT.split(':')[1].strip()}"
        
        # 2. Prediksi MASSAL untuk Riwayat Tabel
        df['AI_Danger_Level'] = predict_danger_level_massal(df, MODEL) 
    else:
        STATUS_TEXT, BG_COLOR, TEXT_COLOR = "N/A", "#888888", "black"
        DETAIL_TEXT = "Model Error atau Data Kosong"
        df['AI_Danger_Level'] = 'N/A' 


# ======================
# KPI METRICS (4 Cards SENSOR)
# ======================
col1, col2, col3, col4 = st.columns(4) 

with col1:
    st.markdown(f"""
    <div style='background: white; padding: 25px; border-radius: 16px; 
          box-shadow: 0px 4px 12px rgba(0,0,0,0.1); text-align: center;'>
      <p style='color: #888; font-size: 14px; margin: 0; font-weight: 500;'>🌡️ Suhu</p>
      <h2 style='color: #ff6b6b; margin: 10px 0 0 0; font-size: 36px; font-weight: bold;'>{df['temperature'].iloc[0]} °C</h2>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div style='background: white; padding: 25px; border-radius: 16px; 
          box-shadow: 0px 4px 12px rgba(0,0,0,0.1); text-align: center;'>
      <p style='color: #888; font-size: 14px; margin: 0; font-weight: 500;'>💨 Gas MQ2</p>
      <h2 style='color: #4ecdc4; margin: 10px 0 0 0; font-size: 36px; font-weight: bold;'>{df['mq2'].iloc[0]}</h2>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div style='background: white; padding: 25px; border-radius: 16px; 
          box-shadow: 0px 4px 12px rgba(0,0,0,0.1); text-align: center;'>
      <p style='color: #888; font-size: 14px; margin: 0; font-weight: 500;'>🔥 Flame</p>
      <h2 style='color: #ff9f43; margin: 10px 0 0 0; font-size: 36px; font-weight: bold;'>{df['flame'].iloc[0]}</h2>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div style='background: white; padding: 25px; border-radius: 16px; 
          box-shadow: 0px 4px 12px rgba(0,0,0,0.1); text-align: center;'>
      <p style='color: #888; font-size: 14px; margin: 0; font-weight: 500;'>💧 Humidity</p>
      <h2 style='color: #5f27cd; margin: 10px 0 0 0; font-size: 36px; font-weight: bold;'>{df['humidity'].iloc[0]} %</h2>
    </div>
    """, unsafe_allow_html=True)


# ------------------------------------
# 🚨 ANALISIS LEVEL BAHAYA AI (Card Warna Dinamis)
# ------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(f"""
<div style='background: {BG_COLOR}; padding: 20px 30px; border-radius: 18px; 
box-shadow: 0px 4px 12px rgba(0,0,0,0.1); text-align: center;'>
<h3 style='color: {TEXT_COLOR}; margin-top: 0; font-weight: 600;'>
Prediksi Risiko Kebakaran (AI Model)
</h3>
<div style='display: flex; justify-content: center; align-items: center; gap: 20px;'>
<h1 style='color: {TEXT_COLOR}; margin: 0; font-size: 60px; font-weight: bold;'>
      <span style='color: white;'>•</span> 
      {STATUS_TEXT}
    </h1>
    <p style='color: {TEXT_COLOR}; font-size: 16px; margin: 0;'>
      {DETAIL_TEXT}
    </p>
  </div>
</div>
""", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True) 

# ======================
# CHARTS
# ======================
st.markdown("<div class='card'>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["🌡 Suhu", "💨 Gas MQ2", "🔥 Flame", "💧 Humidity"])

with tab1:
    fig_suhu = px.line(df, x="waktu", y="temperature", title="Grafik Suhu")
    fig_suhu.update_traces(line_color='#ff6b6b')
    st.plotly_chart(fig_suhu, use_container_width=True)

with tab2:
    fig_mq2 = px.line(df, x="waktu", y="mq2", title="Grafik Gas MQ2")
    fig_mq2.update_traces(line_color='#1cd6c1')
    st.plotly_chart(fig_mq2, use_container_width=True)

with tab3:
    fig_flame = px.line(df, x="waktu", y="flame", title="Grafik Flame")
    fig_flame.update_traces(line_color='#ff8a24')
    st.plotly_chart(fig_flame, use_container_width=True)

with tab4:
    fig_humidity = px.line(df, x="waktu", y="humidity", title="Grafik Humidity")
    fig_humidity.update_traces(line_color='#293fba')
    st.plotly_chart(fig_humidity, use_container_width=True)

st.markdown("</div>", unsafe_allow_html=True)

# ======================
# TABLE (Riwayat Sensor dengan Status AI)
# ======================
st.markdown("<div class='card'>", unsafe_allow_html=True)
st.subheader("📄 Riwayat Sensor")

# Pilih kolom yang akan ditampilkan: Sensor mentah + Hasil Prediksi AI
display_columns = ['waktu', 'temperature', 'mq2', 'flame', 'humidity', 'AI_Danger_Level']

# Rename kolom AI_Danger_Level agar lebih bagus saat ditampilkan
display_df = df[display_columns].rename(columns={'AI_Danger_Level': 'AI Status'})

st.dataframe(display_df, use_container_width=True)

st.markdown("</div>", unsafe_allow_html=True)