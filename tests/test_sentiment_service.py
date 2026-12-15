"""Testy JEDNOSTKOWE serwisu — bez bazy, bez sieci, bez prawdziwego modelu."""
from api.services.sentiment_service import SentimentService
from tests.fakes import FakePredictor


def test_predict_text_returns_model_result():
    result = SentimentService.predict_text("Słaba jakość.", FakePredictor())

    assert result["sentiment_label"] == "Postitive"
    assert result["confidence_score"] == 0.9
    assert result["model_version"] == "fake-v0"
    assert result["execution_time_ms"] >= 0
