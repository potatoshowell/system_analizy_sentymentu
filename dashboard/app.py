import os
import streamlit as st
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Załaduj zmienne z pliku .env
load_dotenv()

# 1. Konfiguracja strony (musi być pierwszą komendą Streamlit w pliku!)
st.set_page_config(
    page_title="System Analizy Sentymentu",
    page_icon="📊",
    layout="wide",   # Rozciąga dashboard na całą szerokość ekranu
    initial_sidebar_state="expanded"
)

# 2. Połączenie z bazą PostgreSQL (pobierane ze zmiennych środowiskowych)
DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5433/sentiment_db")

@st.cache_resource
def get_db_engine():
    """Tworzy pojedynczą pulę połączeń z bazą (singleton)."""
    return create_engine(DB_URL, pool_pre_ping=True)

try:
    engine = get_db_engine()
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    db_connected = True
except Exception as e:
    db_connected = False
    db_error = str(e)


# 3. Widok strony głównej
st.title("🛡️ System Analizy Sentymentu Recenzji")
st.markdown("""
Witaj w panelu analitycznym menedżera produktu. 
System przetwarza opinie o produktach w czasie rzeczywistym przy użyciu modelu **HerBERT**.""")

if db_connected:
    st.success("Połączono z bazą PostgreSQL (port 5433). System gotowy do pracy.")
else:
    st.error(f"Nie udało się połączyć z bazą danych: {db_error}")
    st.info("Sprawdź, czy kontener Docker z PostgreSQL jest uruchomiony (`docker ps`).")

# Czy to nie wywoła się w każdym razie?

st.markdown("""
Wybierz widok z menu po lewej stronie:
* **Overview:** Podsumowanie sentymentu  i trendy w czasie.
* **Products:** Analityka sentymentu per produkt oraz wykrywanie anomalii.
* **MLOps:** Monitorowanie wydajności modelu (latency, pewność predykcji).
""")

