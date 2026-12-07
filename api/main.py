from fastapi import FastAPI
from api.routers import sentiment

# --- IMPORTUJEMY BAZĘ I MODELE ---
from db.session import engine, Base
import db.models  # <--- BARDZO WAŻNE: ten import rejestruje klasy RawReview itp. w obiekcie Base!

# Tworzymy tabele w bazie PostgreSQL przy starcie aplikacji
Base.metadata.create_all(bind=engine)
# ---------------------------------

app = FastAPI(
    title="Sentiment Analytics System API",
    description="Produkcyjne API do analizy sentymentu opinii klientów z użyciem modeli NLP (HerBERT) oraz bazy PostgreSQL.",
    version="1.0.0"
)

app.include_router(sentiment.router)

@app.get("/")
def health_check():
    return {"status": "online", "message": "API analizy sentymentu działa poprawnie!"}