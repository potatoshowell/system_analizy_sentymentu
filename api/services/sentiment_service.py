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
    def process_and_save_review(
        db: Session,
        review_data: ReviewCreate,
        predictor: SentimentPredictor
    ) -> tuple[RawReview, dict]:
        """
        Kompleksowy proces: Zapisuje opinię do bazy, dokonuje predykcji ML
        i zapisuje jej wynik w powiązanej tabeli.
        """
        # 0. Walidacja: czy produkt istnieje? (żeby nie wywalić surowego FK errora z bazy)
        product_exists = db.query(Product.id).filter(
            Product.id == review_data.product_id
        ).first()
        if not product_exists:
            raise ProductNotFoundError(review_data.product_id)

        try:
            # 1. Zapis surowej opinii klienta w tabeli `raw_reviews`
            new_review = RawReview(
                product_id=review_data.product_id,
                text=review_data.review_text,
                original_rating=review_data.original_rating,
                source = review_data.source
            )
            db.add(new_review)
            db.flush()  # Generuje `id` bez zatwierdzania transakcji

            # 2. Przetworzenie tekstu przez model ML
            pred_result = SentimentService.predict_text(review_data.review_text, predictor)

            # 3. Zapis wyniku predykcji w tabeli `sentiment_predictions`
            new_prediction = SentimentPrediction(
                review_id=new_review.id,
                label=pred_result["sentiment_label"],
                confidence_score=pred_result["confidence_score"],
                execution_time_ms=pred_result["execution_time_ms"],
                model_version=pred_result["model_version"]
            )
            db.add(new_prediction)

            # 4. Zatwierdzenie całej transakcji
            db.commit()
            db.refresh(new_review)

            return new_review, pred_result

        except Exception:
            db.rollback()
            raise