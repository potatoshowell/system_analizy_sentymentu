from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from api.services.import_service import InvalidFileError, import_reviews, read_csv
from sources.registry import get_source

router = APIRouter(prefix="/imports", tags=["Imports"])


@router.post("/{source_name}")
def import_csv(source_name: str, file: UploadFile, db: Session = Depends(get_db)):
    """Wgrywa plik CSV w formacie danego sklepu: poprawne wiersze do kolejki, błędne w raporcie."""
    source = get_source(source_name)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Nieznane źródło '{source_name}'",
        )
    try:
        rows = read_csv(file.file.read())
    except InvalidFileError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    return import_reviews(db, source, rows)