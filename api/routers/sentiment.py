from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.schemas.prediction import PredictionRequest, PredictionResponse
from api.schemas.review import ReviewCreate, ReviewResponse
from api.dependencies import get_db, get_model
from api.services.sentiment_service import SentimentService, ProductNotFoundError
from ml.inference import SentimentPredictor

router = APIRouter(prefix="/sentiment", tags=["Sentiment Analytics"])

@router.post("/predict", response_model=PredictionResponse)
def predict_only(
    payload: PredictionRequest,
    predictor: SentimentPredictor = Depends(get_model)
):
    """Szybka analiza sentymentu BEZ zapisu w bazie danych."""
    try:
        result = SentimentService.predict_text(payload.text, predictor)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Błąd podczas analizy tekstu: {str(e)}"
        )

@router.post("/analyze-review", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def analyze_and_save_review(
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    predictor: SentimentPredictor = Depends(get_model)
):
    """Analizuje opinie modelem ML I ZAPISUJE wynik w bazie PostgreSQL."""
    try:
        raw_review, pred_result = SentimentService.process_and_save_review(
            db=db,
            review_data=payload,
            predictor=predictor
        )

        return {
            "review_id": raw_review.id,
            "product_id": raw_review.product_id,
            "review_text": raw_review.text,
            "original_rating": raw_review.original_rating,
            "created_at": raw_review.created_at,
            "prediction": pred_result
        }
    except ProductNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Błąd podczas zapisywania opinii w bazie: {str(e)}"
        )