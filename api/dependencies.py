import os
from typing import Generator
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

# =====================================================================
# 2. ZADANIE: Singleton dla Modelu ML (Ładowanie raz do RAM)
# =====================================================================
class SentimentModelSingleton:
    _predictor: SentimentPredictor | None = None

    @classmethod
    def get_predictor(cls)-> SentimentPredictor:
        """
        Zwraca zainicjalizowaną instancję modelu.
        Jeśli model nie jest jeszcze w pamięci RAM, ładuje go z dysku.
        """
        if cls._predictor is None:
            model_path = os.getenv("MODEL_PATH", "./models/herbert-sentiment-v1")
            print(f"🔄 [MLOps] Ładowanie modelu ML z katalogu: {model_path}...")

            # Ładujemy klasę predyktora z Kroku 1
            cls._predictor = SentimentPredictor(model_path=model_path)

            print("✅ [MLOps] Model HerBERT pomyślnie załadowany do pamięci RAM!")
        return cls._predictor

def get_model()-> SentimentPredictor:
    """
    Funkcja-Zależność dla FastAPI.
    Pozwala wstrzyknąć gotowy model bezpośrednio do endpointu API.
    """
    return SentimentModelSingleton().get_predictor()