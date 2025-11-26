import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import joblib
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
    page_title="IoT Fire Detection System",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ======================
# CUSTOM CSS
# ======================
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #ff6b35 0%, #f7931e 25%, #ff4500 50%, #ff6347 75%, #dc143c 100%);
        padding: 2.5rem;
        border-radius: 20px;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px rgba(255, 107, 53, 0.4);
        text-align: center;
    }
    .ai-status-card {
        padding: 1.5rem 2rem;
        border-radius: 18px;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        text-align: center;
        border: 2px solid rgba(255,255,255,0.2);
    }
    .metric-card {
        background: white;
        padding: 1.8rem;
        border-radius: 16px;
        box-shadow: 0 6px 20px rgba(0,0,0,0.1);
        border-left: 5px solid;
        transition: all 0.3s ease;
        margin-bottom: 1rem;
        position: relative;
        overflow: hidden;
    }
    .metric-card:hover {
        transform: translateY(-8px);
        box-shadow: 0 12px 35px rgba(0,0,0,0.2);
    }
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0;
        right: 0;
        width: 100px;
        height: 100px;
        background: linear-gradient(45deg, rgba(255,255,255,0.1), transparent);
        border-radius: 50%;
        transform: translate(30px, -30px);
    }
    .chart-container {
        background: white;
        padding: 1.5rem;
        border-radius: 16px;
        box-shadow: 0 6px 20px rgba(0,0,0,0.08);
        margin-bottom: 1.5rem;
        border: 1px solid rgba(0,0,0,0.05);
    }
    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 8px;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.7; transform: scale(1.1); }
        100% { opacity: 1; transform: scale(1); }
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
        background: #f8f9fa;
        padding: 8px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        background: white;
        border-radius: 8px;
        padding: 0.7rem 1.2rem;
        border: none;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background: #e9ecef;
    }
    .data-table {
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 6px 20px rgba(0,0,0,0.08);
        border: 1px solid rgba(0,0,0,0.05);
    }
</style>
""", unsafe_allow_html=True)

# Auto-refresh setiap 3 detik
st_autorefresh(interval=3000, key="data_refresh_trigger")

# ======================
# HEADER
# ======================
st.markdown("""
<div class='main-header'>
    <h1 style='color: white; font-size: 3.2rem; font-weight: 700; margin: 0; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);'>
        🔥 Fire Sense Awikwok
    </h1>
    <p style='color: rgba(255,255,255,0.9); font-size: 1.3rem; margin: 0.8rem 0 0 0; font-weight: 300;'>
        Advanced Real-time Monitoring & AI-Powered Alert System
    </p>
</div>
""", unsafe_allow_html=True)

# Load data
df = load_data()

if df.empty:
    st.warning("📡 No sensor data available. Please check your MQTT connection.")
    st.stop() 

df["waktu"] = pd.to_datetime(df["waktu"], errors="coerce")

# ----------------------
# PREDIKSI REAL-TIME & MASSAL
# ----------------------
if MODEL is not None:
    STATUS_TEXT, BG_COLOR, TEXT_COLOR = predict_danger_level_latest(df.iloc[0], MODEL)
    DETAIL_TEXT = f"Level: {STATUS_TEXT.split(':')[1].strip()}"
    df['AI_Danger_Level'] = predict_danger_level_massal(df, MODEL) 
else:
    STATUS_TEXT, BG_COLOR, TEXT_COLOR = "N/A", "#888888", "black"
    DETAIL_TEXT = "Model Error atau Data Kosong"
    df['AI_Danger_Level'] = 'N/A'

# ======================
# AI STATUS CARD (Langsung di bawah header)
# ======================
st.markdown(f"""
<div class='ai-status-card' style='background: {BG_COLOR};'>
    <h3 style='color: {TEXT_COLOR}; margin: 0 0 0.3rem 0; font-weight: 600; font-size: 1.4rem;'>
        🤖 AI Fire Risk Assessment
    </h3>
    <div style='display: flex; justify-content: center; align-items: center; gap: 25px; flex-wrap: wrap;'>
        <h1 style='color: {TEXT_COLOR}; margin: 0; font-size: 3.5rem; font-weight: 800; text-shadow: 2px 2px 4px rgba(0,0,0,0.2);'>
            {STATUS_TEXT}
        </h1>
        <div style='text-align: left;'>
            <p style='color: {TEXT_COLOR}; font-size: 1.1rem; margin: 0; opacity: 0.9;'>
                {DETAIL_TEXT}
            </p>
            <p style='color: {TEXT_COLOR}; font-size: 0.9rem; margin: 5px 0 0 0; opacity: 0.8;'>
                Last Update: {df.iloc[0]['waktu'].strftime('%H:%M:%S')}
            </p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ======================
# SENSOR METRICS
# ======================
st.markdown("### 📊 Real-time Sensor Readings")

latest_data = df.iloc[0]
temp_status = "🟢" if latest_data['temperature'] < 35 else "🟡" if latest_data['temperature'] < 45 else "🔴"
gas_status = "🟢" if latest_data['mq2'] < 300 else "🟡" if latest_data['mq2'] < 500 else "🔴"
flame_status = "🟢" if latest_data['flame'] == 0 else "🔴"
humidity_status = "🟢" if 40 <= latest_data['humidity'] <= 70 else "🟡"

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #ff6b6b;'>
        <div style='display: flex; align-items: center; justify-content: space-between;'>
            <div>
                <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>🌡️ Temperature</p>
                <h2 style='color: #ff6b6b; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{latest_data['temperature']:.1f}°C</h2>
                <p style='color: #888; font-size: 0.8rem; margin: 0;'>Normal: < 35°C</p>
            </div>
            <div style='font-size: 1.8rem;'>{temp_status}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #4ecdc4;'>
        <div style='display: flex; align-items: center; justify-content: space-between;'>
            <div>
                <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>💨 Gas Level</p>
                <h2 style='color: #4ecdc4; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{latest_data['mq2']}</h2>
                <p style='color: #888; font-size: 0.8rem; margin: 0;'>Safe: < 300 ppm</p>
            </div>
            <div style='font-size: 1.8rem;'>{gas_status}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    flame_text = "Detected" if latest_data['flame'] == 1 else "Clear"
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #ff9f43;'>
        <div style='display: flex; align-items: center; justify-content: space-between;'>
            <div>
                <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>🔥 Flame</p>
                <h2 style='color: #ff9f43; margin: 8px 0; font-size: 2rem; font-weight: 700;'>{flame_text}</h2>
                <p style='color: #888; font-size: 0.8rem; margin: 0;'>Status: {latest_data['flame']}</p>
            </div>
            <div style='font-size: 1.8rem;'>{flame_status}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #5f27cd;'>
        <div style='display: flex; align-items: center; justify-content: space-between;'>
            <div>
                <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>💧 Humidity</p>
                <h2 style='color: #5f27cd; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{latest_data['humidity']:.1f}%</h2>
                <p style='color: #888; font-size: 0.8rem; margin: 0;'>Optimal: 40-70%</p>
            </div>
            <div style='font-size: 1.8rem;'>{humidity_status}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ======================
# CHARTS SECTION
# ======================
st.markdown("### 📈 Historical Data Analysis")

recent_df = df.head(100)

tab1, tab2, tab3, tab4 = st.tabs(["🌡️ Temperature Trends", "💨 Gas Level Monitor", "🔥 Flame Detection Log", "💧 Humidity Tracking"])

with tab1:
    st.markdown("<div class='chart-container'>", unsafe_allow_html=True)
    fig_temp = go.Figure()
    fig_temp.add_trace(go.Scatter(
        x=recent_df['waktu'], 
        y=recent_df['temperature'],
        mode='lines+markers',
        name='Temperature',
        line=dict(color='#ff6b6b', width=3),
        marker=dict(size=6, color='#ff6b6b'),
        fill='tonexty',
        fillcolor='rgba(255, 107, 107, 0.1)'
    ))
    fig_temp.add_hline(y=35, line_dash="dash", line_color="orange", annotation_text="⚠️ Warning Level (35°C)")
    fig_temp.add_hline(y=45, line_dash="dash", line_color="red", annotation_text="🚨 Critical Level (45°C)")
    fig_temp.update_layout(
        title="Temperature Monitoring Over Time",
        xaxis_title="Time",
        yaxis_title="Temperature (°C)",
        template="plotly_white",
        height=450,
        showlegend=False
    )
    st.plotly_chart(fig_temp, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with tab2:
    st.markdown("<div class='chart-container'>", unsafe_allow_html=True)
    fig_gas = go.Figure()
    fig_gas.add_trace(go.Scatter(
        x=recent_df['waktu'], 
        y=recent_df['mq2'],
        mode='lines+markers',
        name='Gas Level',
        line=dict(color='#4ecdc4', width=3),
        marker=dict(size=6, color='#4ecdc4'),
        fill='tonexty',
        fillcolor='rgba(78, 205, 196, 0.1)'
    ))
    fig_gas.add_hline(y=300, line_dash="dash", line_color="orange", annotation_text="⚠️ Warning Level (300 ppm)")
    fig_gas.add_hline(y=500, line_dash="dash", line_color="red", annotation_text="🚨 Danger Level (500 ppm)")
    fig_gas.update_layout(
        title="Gas Level Monitoring (MQ2 Sensor)",
        xaxis_title="Time",
        yaxis_title="Gas Concentration (ppm)",
        template="plotly_white",
        height=450,
        showlegend=False
    )
    st.plotly_chart(fig_gas, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with tab3:
    st.markdown("<div class='chart-container'>", unsafe_allow_html=True)
    fig_flame = go.Figure()
    fig_flame.add_trace(go.Scatter(
        x=recent_df['waktu'], 
        y=recent_df['flame'],
        mode='lines+markers',
        name='Flame Status',
        line=dict(color='#ff9f43', width=4),
        marker=dict(size=10, color='#ff9f43')
    ))
    fig_flame.update_layout(
        title="Flame Detection Status Timeline",
        xaxis_title="Time",
        yaxis_title="Flame Detection",
        template="plotly_white",
        height=450,
        yaxis=dict(tickmode='array', tickvals=[0, 1], ticktext=['🟢 Clear', '🔴 Detected']),
        showlegend=False
    )
    st.plotly_chart(fig_flame, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with tab4:
    st.markdown("<div class='chart-container'>", unsafe_allow_html=True)
    fig_humidity = go.Figure()
    fig_humidity.add_trace(go.Scatter(
        x=recent_df['waktu'], 
        y=recent_df['humidity'],
        mode='lines+markers',
        name='Humidity',
        line=dict(color='#5f27cd', width=3),
        marker=dict(size=6, color='#5f27cd'),
        fill='tonexty',
        fillcolor='rgba(95, 39, 205, 0.1)'
    ))
    fig_humidity.add_hline(y=40, line_dash="dash", line_color="blue", annotation_text="📉 Min Optimal (40%)")
    fig_humidity.add_hline(y=70, line_dash="dash", line_color="blue", annotation_text="📈 Max Optimal (70%)")
    fig_humidity.update_layout(
        title="Humidity Level Monitoring",
        xaxis_title="Time",
        yaxis_title="Humidity (%)",
        template="plotly_white",
        height=450,
        showlegend=False
    )
    st.plotly_chart(fig_humidity, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ======================
# DATA TABLE
# ======================
st.markdown("### 📋 Recent Sensor Data Records")

st.markdown("<div class='data-table'>", unsafe_allow_html=True)

# Format dataframe untuk tampilan yang lebih baik
display_df = df.head(25).copy()
display_df['waktu'] = display_df['waktu'].dt.strftime('%Y-%m-%d %H:%M:%S')
display_df['temperature'] = display_df['temperature'].round(1)
display_df['humidity'] = display_df['humidity'].round(1)
display_df['flame'] = display_df['flame'].map({0: '🟢 Clear', 1: '🔴 Detected'})

# Rename columns
display_df = display_df.rename(columns={
    'waktu': '🕐 Timestamp',
    'temperature': '🌡️ Temp (°C)',
    'mq2': '💨 Gas (ppm)',
    'flame': '🔥 Flame',
    'humidity': '💧 Humidity (%)',
    'AI_Danger_Level': '🤖 AI Status'
})

st.dataframe(
    display_df[['🕐 Timestamp', '🌡️ Temp (°C)', '💨 Gas (ppm)', '🔥 Flame', '💧 Humidity (%)', '🤖 AI Status']],
    use_container_width=True,
    height=400
)

st.markdown("</div>", unsafe_allow_html=True)

# ======================
# SYSTEM STATISTICS
# ======================
st.markdown("### 📈 System Statistics Overview")

avg_temp = df['temperature'].mean()
avg_gas = df['mq2'].mean()
avg_humidity = df['humidity'].mean()
flame_detections = df['flame'].sum()
total_records = len(df)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #ff6b6b;'>
        <div style='text-align: center;'>
            <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>🌡️ Avg Temperature</p>
            <h2 style='color: #ff6b6b; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{avg_temp:.1f}°C</h2>
            <p style='color: #888; font-size: 0.8rem; margin: 0;'>Overall average</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #4ecdc4;'>
        <div style='text-align: center;'>
            <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>💨 Avg Gas Level</p>
            <h2 style='color: #4ecdc4; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{avg_gas:.0f}</h2>
            <p style='color: #888; font-size: 0.8rem; margin: 0;'>ppm average</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #5f27cd;'>
        <div style='text-align: center;'>
            <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>💧 Avg Humidity</p>
            <h2 style='color: #5f27cd; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{avg_humidity:.1f}%</h2>
            <p style='color: #888; font-size: 0.8rem; margin: 0;'>Overall average</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class='metric-card' style='border-left-color: #ff9f43;'>
        <div style='text-align: center;'>
            <p style='color: #666; font-size: 0.95rem; margin: 0; font-weight: 500;'>🔥 Flame Detections</p>
            <h2 style='color: #ff9f43; margin: 8px 0; font-size: 2.4rem; font-weight: 700;'>{flame_detections}</h2>
            <p style='color: #888; font-size: 0.8rem; margin: 0;'>Total incidents</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Total Records di bawah dengan lebar penuh
st.markdown(f"""
<div class='metric-card' style='border-left-color: #667eea; margin-top: 1rem;'>
    <div style='text-align: center;'>
        <p style='color: #666; font-size: 1.1rem; margin: 0; font-weight: 500;'>📊 Total Database Records</p>
        <h2 style='color: #667eea; margin: 10px 0; font-size: 3rem; font-weight: 700;'>{total_records:,}</h2>
        <p style='color: #888; font-size: 0.9rem; margin: 0;'>Complete sensor data entries in database</p>
    </div>
</div>
""", unsafe_allow_html=True)