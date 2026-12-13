import logging
import requests
from sqlalchemy.orm import Session

from config import settings
from db.session import SessionLocal
from db.models import StagingReview

# Konfiguracja czytelnych logów w konsoli
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s"
)
logger = logging.getLogger(__name__)

REVIEWS_ENDPOINT = "/reviews"


def replay_single_batch() -> None:
    """Główna funkcja wykonująca jeden cykl pobrania i wysyłki danych."""
    api_url = settings.api_url + REVIEWS_ENDPOINT
    batch_size = settings.ingestion_batch_size
    timeout = settings.api_timeout_seconds

    # 1. Otwieramy sesję z bazą PostgreSQL
    db: Session = SessionLocal()
    try:
        # 2. Pobieramy najstarsze rekordy, które jeszcze nie były wysłane
        staging_records = (
            db.query(StagingReview)
            .filter(StagingReview.is_processed.is_(False))
            .order_by(StagingReview.id)
            .limit(batch_size)
            .all()
        )

        if not staging_records:
            logger.warning("Brak nowych opinii w staging_reviews do przetworzenia.")
            return

        # 3. Wysyłamy każdy pobrany rekord
        for record in staging_records:
            payload = {
                "product_id": record.product_id,
                "review_text": record.text,
                "original_rating": record.rating,
                "source": "simulator_replay"
            }

            try:
                response = requests.post(api_url, json=payload, timeout=timeout)
            except requests.exceptions.RequestException as req_err:
                # Brak połączenia / przekroczony czas — błąd przejściowy.
                # Rekordu NIE oznaczamy: spróbujemy ponownie w następnym cyklu.
                logger.error(f"Nie udało się połączyć z API ({api_url}): {req_err}")
                continue

            if response.status_code == 202:
                # Przyjęto do kolejki — wynik analizy pojawi się w bazie, gdy przetworzy ją worker.
                review_id = response.json().get("review_id")
                logger.info(
                    f"Wysłano opinię [ID staging: {record.id}] dla produktu ID {record.product_id} "
                    f"→ review_id {review_id} (pending)"
                )
                record.is_processed = True
                db.commit()

            elif 400 <= response.status_code < 500:
                # Błąd klienta (np. 404 brak produktu, 422 zły format) — błąd trwały:
                # te same dane zawsze dadzą ten sam błąd. Pomijamy rekord, żeby nie blokował kolejnych.
                logger.warning(
                    f"Pominięto opinię [ID staging: {record.id}] — API odrzuciło dane "
                    f"[Status {response.status_code}]: {response.text}"
                )
                record.is_processed = True
                db.commit()

            else:
                # Błąd serwera (5xx) — błąd przejściowy po stronie API.
                # Rekordu NIE oznaczamy: spróbujemy ponownie w następnym cyklu.
                logger.error(
                    f"Błąd serwera API [Status {response.status_code}] — ponowię w następnym cyklu."
                )

    except Exception as db_err:
        logger.error(f"Wystąpił nieoczekiwany błąd bazy danych: {db_err}")
        db.rollback()
    finally:
        # Zawsze zamykamy sesję, aby nie blokować połączeń do bazy
        db.close()


if __name__ == "__main__":
    # Pozwala przetestować ręcznie pojedynczy strzał: `python -m ingestion.replay`
    replay_single_batch()
