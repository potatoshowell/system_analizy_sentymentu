import logging
import time

from sqlalchemy.exc import OperationalError

from api.services.sentiment_service import SentimentService
from config import settings
from db.models import RawReview
from db.session import SessionLocal
from ml.inference import SentimentPredictor

logging.basicConfig(level=logging.INFO, format="%(asctime)s [worker] %(message)s")
logger = logging.getLogger(__name__)


def reset_stuck_reviews() -> None:
    """Po awarii workera opinie mogły zostać w 'processing'. Skoro dopiero startujemy — nikt ich nie przetwarza."""
    with SessionLocal() as db:
        count = (
            db.query(RawReview)
            .filter(RawReview.status == "processing")
            .update({"status": "pending"})
        )
        db.commit()
        if count:
            logger.info(f"Przywrócono {count} opinii z 'processing' do 'pending'.")


def claim_next_review(db) -> RawReview | None:
    """Bierze najstarszą opinię 'pending' i od razu oznacza ją jako 'processing'."""
    review = (
        db.query(RawReview)
        .filter(RawReview.status == "pending")
        .order_by(RawReview.id)
        .with_for_update(skip_locked=True)
        .first()
    )
    if review is not None:
        review.status = "processing"
        db.commit()
    return review


def run() -> None:
    logger.info(f"Ładowanie modelu z {settings.model_path}...")
    predictor = SentimentPredictor(model_path=settings.model_path)
    reset_stuck_reviews()
    logger.info("Worker gotowy, czekam na opinie.")

    db_down = False

    while True:
        try:
            with SessionLocal() as db:
                review = claim_next_review(db)
                if db_down:
                    logger.info("Połączenie z bazą danych przywrócone.")
                    db_down = False
                if review is None:
                    time.sleep(settings.worker_poll_seconds)
                    continue

                SentimentService.process_review(db, review, predictor)
                logger.info(f"Opinia {review.id}: {review.status}")
        except OperationalError:
            if not db_down:
                logger.warning("Błąd bazy danych, ponawiam za chwilę.")
                db_down = True
            time.sleep(settings.worker_poll_seconds)
        except Exception:
            logger.exception("Błąd workera, ponawiam za chwilę.")
            time.sleep(settings.worker_poll_seconds)


if __name__ == "__main__":
    run()