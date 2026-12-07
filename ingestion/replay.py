import logging
import requests
import yaml
from pathlib import Path
from sqlalchemy.orm import Session

from db.session import SessionLocal
from db.models import StagingReview

# Konfiguracja czytelnych logów w konsoli
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s"
)
logger = logging.getLogger(__name__)

# Bezpieczne określenie ścieżki do config.yaml względem tego pliku
CONFIG_PATH = Path(__file__).parent / "config.yaml"


def load_config() -> dict:
    """Wczytuje ustawienia z pliku YAML."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def replay_single_batch() -> None:
    """Główna funkcja wykonująca jeden cykl pobrania i wysyłki danych."""
    config = load_config()
    api_url = config["api"]["url"]
    batch_size = config["simulation"].get("batch_size", 1)
    timeout = config["api"].get("timeout_seconds", 10)

    # 1. Otwieramy sesję z bazą PostgreSQL
    db: Session = SessionLocal()
    try:
        # 2. Pobieramy rekordy, które jeszcze nie były przetworzone
        staging_records = (
            db.query(StagingReview)
            .filter(StagingReview.is_processed == False)
            .limit(batch_size)
            .all()
        )

        if not staging_records:
            logger.warning("Brak nowych opinii w staging_reviews do przetworzenia.")
            return

        # 3. Przetwarzamy każdy pobrany rekord
        for record in staging_records:
            payload = {
                "product_id": record.product_id,
                "review_text": record.text,
                "original_rating": record.rating,
                "source": "simulator_replay"
            }

            try:
                # 4. Wysyłamy żądanie HTTP do FastAPI
                response = requests.post(api_url, json=payload, timeout=timeout)

                # Status 201 oznacza, że FastAPI pomyślnie przetworzyło i zapisało opinię
                if response.status_code == 201:
                    data = response.json()
                    pred = data.get("prediction", {})
                    
                    logger.info(
                        f"Wysłano opinię [ID staging: {record.id}] dla produktu ID {record.product_id} | "
                        f"Wynik AI: {pred.get('sentiment_label')} (pewność: {pred.get('confidence_score', 0):.2f})"
                    )

                    # 5. Oznaczamy rekord jako skonsumowany
                    record.is_processed = True
                    db.commit()
                else:
                    logger.error(
                        f"Błąd API [Status {response.status_code}]: {response.text}"
                    )

            except requests.exceptions.RequestException as req_err:
                logger.error(f"Nie udało się połączyć z API ({api_url}): {req_err}")

    except Exception as db_err:
        logger.error(f"Wystąpił nieoczekiwany błąd bazy danych: {db_err}")
        db.rollback()
    finally:
        # Zawsze zamykamy sesję, aby nie blokować połączeń do bazy
        db.close()


if __name__ == "__main__":
    # Pozwala przetestować ręcznie pojedynczy strzał: `python -m ingestion.replay`
    replay_single_batch()