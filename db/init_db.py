from db.session import engine, Base
from db.models import Product, StagingReview, RawReview, SentimentPrediction

def init_db():
    print("Tworzenie tabel w bazie danych PostgreSQL...")
    # Base.metadata.create_all wysyła zapytania SQL tworzące tabele, jeśli jeszcze nie istnieją
    Base.metadata.create_all(bind=engine)
    print("Tabele zostaly pomyslnie utworzone!")

if __name__ == "__main__":
    init_db()