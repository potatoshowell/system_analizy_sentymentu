"""Testy INTEGRACYJNE kolejki — funkcje workera na prawdziwej bazie testowej, udawany model."""
from api.services.sentiment_service import SentimentService
from db.models import RawReview, SentimentPrediction
from tests.fakes import FailingPredictor, FakePredictor
from worker.main import claim_next_review, reset_stuck_reviews


def add_review(db, product, status="pending", text="Opinia testowa.") -> RawReview:
    review = RawReview(product_id=product.id, text=text, source="test", status=status)
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def test_process_review_saves_prediction_and_marks_done(db, product):
    review = add_review(db, product, status="processing")

    SentimentService.process_review(db, review, FakePredictor())

    db.refresh(review)
    assert review.status == "done"
    prediction = db.query(SentimentPrediction).filter_by(review_id=review.id).one()
    assert prediction.label == "Negative"
    assert prediction.model_version == "fake-v0"


def test_process_review_marks_failed_when_model_crashes(db, product):
    review = add_review(db, product, status="processing")

    SentimentService.process_review(db, review, FailingPredictor())

    db.refresh(review)
    assert review.status == "failed"
    assert "model się zepsuł" in review.error_message
    # Opinia NIE przepadła (jest w bazie jako failed), predykcji brak.
    assert db.query(SentimentPrediction).count() == 0


def test_process_review_marks_failed_when_saving_prediction_fails(db, product):
    # Opinia ma już predykcję — druga łamie `unique` na review_id i wywala się dopiero przy COMMIT,
    # czyli gdy zepsuta predykcja leży już w sesji. Ten test sprawdza `db.rollback()` w process_review:
    # bez niego drugi commit (status failed) rzuca PendingRollbackError i opinia nie dostaje statusu.
    review = add_review(db, product, status="processing")
    db.add(SentimentPrediction(review_id=review.id, label="Positive", confidence_score=0.5,
                               execution_time_ms=1, model_version="old"))
    db.commit()

    SentimentService.process_review(db, review, FakePredictor())

    db.refresh(review)
    assert review.status == "failed"
    assert review.error_message  # opis błędu bazy zapisany
    assert db.query(SentimentPrediction).count() == 1  # stara została, nowa się nie dopisała


def test_claim_takes_oldest_pending_and_marks_processing(db, product):
    add_review(db, product, status="done")
    oldest_pending = add_review(db, product, status="pending")
    add_review(db, product, status="pending")

    claimed = claim_next_review(db)

    assert claimed.id == oldest_pending.id
    assert claimed.status == "processing"


def test_claim_returns_none_when_queue_empty(db, product):
    add_review(db, product, status="done")
    add_review(db, product, status="failed")

    assert claim_next_review(db) is None


def test_reset_stuck_reviews_returns_processing_to_pending(db, product):
    stuck = add_review(db, product, status="processing")
    finished = add_review(db, product, status="done")

    reset_stuck_reviews()

    db.refresh(stuck)
    db.refresh(finished)
    assert stuck.status == "pending"
    assert finished.status == "done"  # nie rusza innych statusów
