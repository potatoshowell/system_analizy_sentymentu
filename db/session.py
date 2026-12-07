import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv

# Wczytujemy zmienne z pliku .env
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgrespassword@localhost:5433/sentiment_db")

# Engine to główny obiekt zarządzający połączeniem z bazą
engine = create_engine(DATABASE_URL, echo=False)

# SessionLocal to fabryka sesji - tworzy obiekty do wykonywania zapytań
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base to klasa bazowa, po której będą dziedziczyć wszystkie nasze tabele
class Base(DeclarativeBase):
    pass

def get_db():
    """Funkcja pomocnicza (generator) do pobierania sesji bazy danych w API."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()