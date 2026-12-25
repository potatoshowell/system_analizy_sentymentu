from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional
from api.schemas.prediction import PredictionResponse

class ReviewCreate(BaseModel):
    """Dane potrzebne do dodania nowej recenzji do systemu."""
    product_id: int = Field(..., description="ID produktu, którego dotyczy opinia", json_schema_extra={"example": 1})
    review_text: str = Field(..., min_length=3, description="Treść opinii", 
                             json_schema_extra={"example": "Słaba jakość, plastiki skrzypią."})
    original_rating: Optional[int] = Field(None, ge=1, le=5, description="Gwiazdki przyznane przez klienta (1-5)")
    source: str = Field("user_input", description="Źródło opinii (np. user_input, web_scraper, simulator)")
    external_id: Optional[str] = Field(
        None, 
        max_length=100,
        coerce_numbers_to_str=True,
        description="Numer opinii w systemie sklepu; chroni przed podwójnym zapisem",)

class ReviewAccepted(BaseModel):
    """Odpowiedź 202: opinia przyjęta do kolejki, wynik analizy będzie później."""
    review_id: int
    status: str

class ReviewResponse(BaseModel):
    """Pełna odpowiedź zwrotna po zapisie do bazy i przeanalizowaniu przez ML."""
    review_id: int
    product_id: int
    review_text: str
    original_rating: Optional[int]
    created_at: datetime
    prediction: Optional[PredictionResponse] = None
    # Kluczowe! Pozwala Pydanticowi automatycznie konwertować obiekty z bazy danych (SQLAlchemy ORM) na JSON.
    model_config = ConfigDict(from_attributes=True)