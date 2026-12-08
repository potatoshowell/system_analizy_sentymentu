from fastapi import FastAPI
from api.routers import sentiment


app = FastAPI(
    title="Sentiment Analytics System API",
    description="Produkcyjne API do analizy sentymentu opinii klientów z użyciem modeli NLP (HerBERT).",
    version="1.0.0"
)

app.include_router(sentiment.router)

@app.get("/")
def health_check():
    return {"status": "online", "message": "API analizy sentymentu działa poprawnie!"}