import os
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="Overview | AI Sentiment", layout="wide")
st.title("📈 Przegląd Globalny (Overview)")

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgrespassword@127.0.0.1:5433/sentiment_db")
engine = create_engine(DB_URL)

@st.cache_data(ttl=10)
def load_kpi_and_timeline():
    query = """
    SELECT 
        DATE(r.created_at) AS review_date,
        p.label AS sentiment,
        COUNT(*) AS total_count
    FROM raw_reviews r
    JOIN sentiment_predictions p ON r.id = p.review_id
    GROUP BY DATE(r.created_at), p.label
    ORDER BY review_date ASC;
    """
    return pd.read_sql(query, engine)

try:
    df = load_kpi_and_timeline()
except Exception as e:
    st.error(f"Błąd odczytu bazy: {e}")
    st.stop()

if df.empty:
    st.warning("Brak przeanalizowanych recenzji w bazie. Uruchom symulator strumienia lub wyślij zapytania do API.")
    st.stop()

# 1. Metryki KPI na górze strony
total_reviews = df["total_count"].sum()
pos_count = df[df["sentiment"].str.lower() == "positive"]["total_count"].sum()
neg_count = df[df["sentiment"].str.lower() == "negative"]["total_count"].sum()
neu_count = df[df["sentiment"].str.lower() == "neutral"]["total_count"].sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Łącznie opinii", f"{total_reviews:,}")
col2.metric("Pozytywne", f"{(pos_count/total_reviews)*100:.1f}%", f"{pos_count} szt.")
col3.metric("Negatywne", f"{(neg_count/total_reviews)*100:.1f}%", f"{neg_count} szt.", delta_color="inverse")
col4.metric("Neutralne", f"{(neu_count/total_reviews)*100:.1f}%", f"{neu_count} szt.", delta_color="off")

st.divider()

# 2. Wykresy
col_chart1, col_chart2 = st.columns([2, 1])

with col_chart1:
    st.subheader("Dynamika sentymentu w czasie")
    fig_timeline = px.line(
        df,
        x="review_date",
        y="total_count",
        color="sentiment",
        color_discrete_map={
            "positive": "#2ecc71",
            "neutral": "#95a5a6",
            "negative": "#e74c3c",
            "POSITIVE": "#2ecc71",
            "NEUTRAL": "#95a5a6",
            "NEGATIVE": "#e74c3c"
        },
        markers=True,
        labels={"review_date": "Data", "total_count": "Liczba recenzji", "sentiment": "Sentyment"}
    )
    st.plotly_chart(fig_timeline, use_container_width=True)

with col_chart2:
    st.subheader("Struktura udziału")
    summary_df = df.groupby("sentiment")["total_count"].sum().reset_index()
    fig_pie = px.pie(
        summary_df,
        names="sentiment",
        values="total_count",
        color="sentiment",
        color_discrete_map={
            "positive": "#2ecc71",
            "neutral": "#95a5a6",
            "negative": "#e74c3c",
            "POSITIVE": "#2ecc71",
            "NEUTRAL": "#95a5a6",
            "NEGATIVE": "#e74c3c"
        },
        hole=0.4
    )
    st.plotly_chart(fig_pie, use_container_width=True)