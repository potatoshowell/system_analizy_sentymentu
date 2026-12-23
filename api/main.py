from contextlib import asynccontextmanager

from config import settings
from ml.inference import SentimentPredictor

from fastapi import FastAPI
from api.routers import sentiment, health, reviews, webhooks, imports


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- przy starcei api ---
    print(f"Ładowanie modelu z {settings.model_path}...")
    app.state.predictor = SentimentPredictor(model_path=settings.model_path)
    print("Model załadowany.")
    yield
    # --- przy zamykaniu API (Ctrl+C) --- nic nie trzeba sprzątać


app = FastAPI(
    title="Sentiment Analytics System API",
    description="Produkcyjne API do analizy sentymentu opinii klientów z użyciem modeli NLP (HerBERT).",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(sentiment.router)

app.include_router(health.router)

app.include_router(reviews.router)

app.include_router(webhooks.router)

app.include_router(imports.router)