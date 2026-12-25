from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from api.schemas.review import ReviewCreate, ReviewAccepted
from api.services.sentiment_service import SentimentService, ProductNotFoundError

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewAccepted, status_code=status.HTTP_202_ACCEPTED)
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    """Przyjmuje opinię do analizy. Wynik pojawi się w bazie, gdy przetworzy ją worker."""
    try:
        review, created = SentimentService.create_review(db, payload)
    except ProductNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return {"review_id": review.id, "status": review.status}

