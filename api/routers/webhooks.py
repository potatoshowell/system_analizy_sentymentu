from fastapi import APIRouter, Depends, HTTPException, status, Response
from pydantic import ValidationError
from sqlalchemy.orm import Session

from api.dependencies import get_db
from api.schemas.review import ReviewAccepted
from api.services.sentiment_service import SentimentService, ProductNotFoundError
from sources.registry import get_source

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/{source_name}", response_model=ReviewAccepted, status_code=status.HTTP_202_ACCEPTED)
def receive_review(source_name: str, payload: dict, response: Response, db: Session = Depends(get_db)):
    """Przyjmuje opinię w formacie danego sklepu i dodaje ją do kolejki."""
    # 1. Znajdź adapter
    source = get_source(source_name)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Nieznane źródło '{source_name}'",
        )

    # 2. Przetłumacz na nasz format
    try:
        review_data = source.to_review(payload)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=e.errors(include_url=False, include_context=False),
        )

    # 3. Zapisz do kolejki
    try:
        review, created = SentimentService.create_review(db, review_data)
 
    except ProductNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    
    if not created:
        response.status_code = status.HTTP_200_OK
        
    return {"review_id": review.id, "status": review.status}