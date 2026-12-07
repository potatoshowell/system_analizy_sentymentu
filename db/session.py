from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from config import settings

# Engine to główny obiekt zarządzający połączeniem z bazą
engine = create_engine(settings.database_url, echo=False)

# SessionLocal to fabryka sesji - tworzy obiekty do wykonywania zapytań
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base to klasa bazowa, po której będą dziedziczyć wszystkie nasze tabele
class Base(DeclarativeBase):
    pass
