import os
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="Produkty | AI Sentiment", layout="wide")
st.title("📦 Analityka per Produkt")

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgrespassword@127.0.0.1:5433/sentiment_db")
engine = create_engine(DB_URL)

@st.cache_data(ttl=10)
def load_products_summary():
    query = """
    SELECT 
        prod.id AS product_id,
        prod.name AS product_name,
        prod.category,
        COUNT(r.id) AS total_reviews,
        COUNT(CASE WHEN LOWER(p.label) = 'negative' THEN 1 END) AS negative_reviews,
        ROUND(AVG(p.confidence_score)::numeric, 3) AS avg_confidence
    FROM products prod
    LEFT JOIN raw_reviews r ON prod.id = r.product_id
    LEFT JOIN sentiment_predictions p ON r.id = p.review_id
    GROUP BY prod.id, prod.name, prod.category
    HAVING COUNT(r.id) > 0
    ORDER BY negative_reviews DESC;
    """
    return pd.read_sql(query, engine)

df_prods = load_products_summary()

if df_prods.empty:
    st.warning("Brak danych produktowych z przypisanymi opiniami.")
    st.stop()

# Wyliczenie % negatywów
df_prods["negative_ratio_%"] = (df_prods["negative_reviews"] / df_prods["total_reviews"]) * 100

st.subheader("Ranking problematycznych produktów (Najwięcej negatywnych opinii)")
st.dataframe(
    df_prods[["product_name", "category", "total_reviews", "negative_reviews", "negative_ratio_%", "avg_confidence"]],
    use_container_width=True,
    hide_index=True
)

st.divider()

# Szczegółowa inspekcja konkretnego produktu
selected_product = st.selectbox("Wybierz produkt do szczegółowej inspekcji:", df_prods["product_name"].unique())

@st.cache_data(ttl=10)
def load_product_feed(prod_name):
    query = """
    SELECT 
        r.created_at,
        r.text AS review_text,
        p.label AS sentiment,
        ROUND(p.confidence_score::numeric, 2) AS confidence
    FROM products prod
    JOIN raw_reviews r ON prod.id = r.product_id
    JOIN sentiment_predictions p ON r.id = p.review_id
    WHERE prod.name = %(pname)s
    ORDER BY r.created_at DESC
    LIMIT 50;
    """
    return pd.read_sql(query, engine, params={"pname": prod_name})

feed_df = load_product_feed(selected_product)

st.subheader(f"Ostatnie opinie dla: {selected_product}")
# Podświetlenie kolumny z sentymentem w tabeli
st.dataframe(feed_df, use_container_width=True, hide_index=True)