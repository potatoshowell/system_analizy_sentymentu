from fastapi import APIRouter, Depends, HTTPException, status

from api.schemas.prediction import PredictionRequest, PredictionResponse
from api.dependencies import get_model
from api.services.sentiment_service import SentimentService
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
