from typing import Generator

from fastapi import Request

from db.session import SessionLocal
from ml.inference import SentimentPredictor


# =====================================================================
# 1. ZADANIE: Zarządzanie sesjami Bazy Danych
# =====================================================================
def get_db() -> Generator:
    """
    Tworzy nową sesję bazy danych dla każdego zapytania HTTP.
    Po zakończeniu obsługi zapytania (nawet jeśli wystąpił błąd)
    automatycznie zamyka połączenie.
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_model(request: Request) -> SentimentPredictor:
    """
    Funkcja-Zależność dla FastAPI.
    Pozwala wstrzyknąć gotowy model bezpośrednio do endpointu API.
    """
    return request.app.state.predictor