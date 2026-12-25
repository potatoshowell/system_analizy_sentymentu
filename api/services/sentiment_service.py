import time
from sqlalchemy.orm import Session
from db.models import Product, RawReview, SentimentPrediction
from api.schemas.review import ReviewCreate
from ml.inference import SentimentPredictor


class ProductNotFoundError(Exception):
    """Podnoszony, gdy produkt o podanym ID nie istnieje w bazie."""
    def __init__(self, product_id: int):
        self.product_id = product_id
        super().__init__(f"Produkt o id={product_id} nie istnieje.")


class SentimentService:
    @staticmethod
    def predict_text(text: str, predictor: SentimentPredictor) -> dict:
        start_time = time.perf_counter()
        label, confidence = predictor.predict(text)
        end_time = time.perf_counter()
        execution_time_ms = int((end_time - start_time) * 1000)

        return {
            "sentiment_label": label,
            "confidence_score": confidence,
            "execution_time_ms": execution_time_ms,
            "model_version": predictor.version
        }

    @staticmethod
    def process_review(db: Session, review: RawReview, predictor: SentimentPredictor) -> None:
        """Analizuje jedną opinię z kolejki i zapisuje wynik. Przy błędzie oznacza ją jako failed."""
        try:
            pred_result = SentimentService.predict_text(review.text, predictor)

            new_prediction = SentimentPrediction(
                            review_id=review.id,
                            label=pred_result["sentiment_label"],
                            confidence_score=pred_result["confidence_score"],
                            execution_time_ms=pred_result["execution_time_ms"],
                            model_version=pred_result["model_version"]
                        )
            db.add(new_prediction)
            
            review.status = "done"
            db.commit()

        except Exception as e:
            db.rollback()
            review.status = "failed"
            review.error_message = str(e)
            db.commit()

    @staticmethod
    def create_review(db: Session, review_data: ReviewCreate) -> tuple[RawReview, bool]:
        """Zapisuje opinię w kolejce. Zwraca (opinia, czy_nowa); duplikat ze sklepu nie jest zapisywany drugi raz."""
        product_exists = db.query(Product.id).filter(
            Product.id == review_data.product_id
        ).first()
        if not product_exists:
            raise ProductNotFoundError(review_data.product_id)

        # 1. Duplikat: ten sam sklep wysłał już opinię o tym numerze
        if review_data.external_id is not None:
            existing = db.query(RawReview).filter(
                RawReview.source == review_data.source,
                RawReview.external_id == review_data.external_id,
            ).first()
            if existing:
                return existing, False

        # 2. Zapis surowej opinii klienta w tabeli `raw_reviews`
        new_review = RawReview(
            product_id=review_data.product_id,
            text=review_data.review_text,
            original_rating=review_data.original_rating,
            source=review_data.source,
            external_id=review_data.external_id,
            status="pending"
        )
        db.add(new_review)

        # 3. Zapis do bazy
        db.commit()
        db.refresh(new_review)
        
        return new_review, True


