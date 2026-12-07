from pydantic import BaseModel, Field

class PredictionRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=3,
        description="Tekst opinii do analizy",
        json_schema_extra={"example": "Klawiatura jest świetna, cicha i bardzo wygodna!"}
    )

class PredictionResponse(BaseModel):
    """To zwróci nasze API po przetworzeniu tekstu przez model HerBERT."""
    sentiment_label: str = Field(..., description="Klasa: POSITIVE, NEUTRAL, NEGATIVE")
    confidence_score: float = Field(..., description="Pewność modelu w zakresem 0.0 - 1.0")
    execution_time_ms: int = Field(..., description="Czas działania modelu w milisekundach")
    model_version: str = Field(..., description="Identyfikator wersji użytego modelu ML")
    