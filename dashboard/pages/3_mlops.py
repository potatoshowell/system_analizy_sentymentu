import os
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="MLOps Monitoring", layout="wide")
st.title("⚙️ Monitoring Modelu HerBERT (MLOps)")

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgrespassword@127.0.0.1:5433/sentiment_db")
engine = create_engine(DB_URL)

@st.cache_data(ttl=10)
def load_ml_metrics():
    query = """
    SELECT 
        id,
        label,
        confidence_score,
        execution_time_ms,
        created_at
    FROM sentiment_predictions
    ORDER BY created_at DESC
    LIMIT 2000;
    """
    return pd.read_sql(query, engine)

df_ml = load_ml_metrics()

if df_ml.empty:
    st.warning("Brak logów z inferencji modelu.")
    st.stop()

# 1. Metryki wydajnościowe (KPI inżynieryjne)
avg_latency = df_ml["execution_time_ms"].mean()
p95_latency = df_ml["execution_time_ms"].quantile(0.95)
avg_conf = df_ml["confidence_score"].mean()

col1, col2, col3 = st.columns(3)
col1.metric("Średni czas inferencji (Mean Latency)", f"{avg_latency:.1f} ms")
col2.metric("95. percentyl opóźnienia (p95)", f"{p95_latency:.1f} ms")
col3.metric("Średnia pewność klasyfikacji", f"{avg_conf:.1%}")

st.divider()

# 2. Histogramy
col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    st.subheader("Rozkład opóźnienia modelu (Execution Time [ms])")
    fig_lat = px.histogram(
        df_ml,
        x="execution_time_ms",
        nbins=25,
        color_discrete_sequence=["#2980b9"],
        labels={"execution_time_ms": "Czas [ms]"}
    )
    st.plotly_chart(fig_lat, use_container_width=True)

with col_chart2:
    st.subheader("Rozkład pewności modelu (Confidence Score)")
    fig_conf = px.histogram(
        df_ml,
        x="confidence_score",
        nbins=20,
        color="label",
        color_discrete_map={"positive": "#2ecc71", "neutral": "#95a5a6", "negative": "#e74c3c"},
        labels={"confidence_score": "Confidence (0-1)", "label": "Klasa"}
    )
    st.plotly_chart(fig_conf, use_container_width=True)