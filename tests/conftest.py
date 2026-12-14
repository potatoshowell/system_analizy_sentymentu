"""Wspólne przygotowanie testów (pytest wczytuje ten plik automatycznie przed testami).

Testy integracyjne działają na OSOBNEJ bazie `sentiment_test` — przed każdym testem jest ona czyszczona,
więc nigdy nie mogą dotknąć bazy z danymi deweloperskimi (`sentiment_db`).
"""
import os

# Adres bazy testowej trzeba ustawić PRZED importem `config` i `db`:
# `settings` i `engine` tworzą się w momencie importu i od razu czytają DATABASE_URL.
# Zmienna środowiskowa ma pierwszeństwo przed plikiem .env (pydantic-settings).
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgrespassword@127.0.0.1:5433/sentiment_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from db.init_db import init_db  # noqa: E402
from db.models import Product  # noqa: E402
from db.session import SessionLocal, engine  # noqa: E402
from tests.fakes import FakePredictor  # noqa: E402


def _create_test_database_if_missing() -> None:
    """Tworzy bazę `sentiment_test`, jeśli jej nie ma (łączymy się z bazą systemową `postgres`)."""
    url = make_url(TEST_DATABASE_URL)
    admin_engine = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """Raz na całe uruchomienie testów: bezpiecznik, utworzenie bazy, migracje Alembic."""
    database_name = make_url(TEST_DATABASE_URL).database
    if not database_name.endswith("_test"):
        # Bezpiecznik: testy czyszczą tabele — nigdy na bazie, która nie jest testowa.
        pytest.exit(f"Odmowa uruchomienia testów na bazie '{database_name}' (nazwa musi kończyć się na _test).")

    _create_test_database_if_missing()
    init_db()  # alembic upgrade head — przy okazji sprawdza, że migracje działają na pustej bazie
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    """Przed KAŻDYM testem: pusta baza, liczniki id od 1. Testy nie wpływają na siebie nawzajem."""
    with engine.begin() as conn:
        conn.execute(text(
            "TRUNCATE products, staging_reviews, raw_reviews, sentiment_predictions RESTART IDENTITY CASCADE"
        ))


@pytest.fixture
def db():
    """Sesja bazy dla testu; zamykana po teście."""
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def product(db) -> Product:
    """Jeden produkt w bazie — większość testów go potrzebuje (opinia musi dotyczyć produktu)."""
    item = Product(name="Słuchawki testowe", category="Elektronika")
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@pytest.fixture
def client():
    """Klient HTTP do API z udawanym modelem.

    Bez `with TestClient(...)` FastAPI nie uruchamia `lifespan`, więc prawdziwy model się nie wczytuje —
    w jego miejsce wkładamy FakePredictor do `app.state`, skąd biorą go `get_model` i `/health`.
    """
    from api.main import app

    app.state.predictor = FakePredictor()
    yield TestClient(app)
    del app.state.predictor
