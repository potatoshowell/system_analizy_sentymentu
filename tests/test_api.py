"""Testy INTEGRACYJNE API — prawdziwe zapytania HTTP (TestClient) i prawdziwa baza testowa, udawany model."""
from db.models import RawReview, SentimentPrediction


def test_post_review_returns_202_and_saves_pending(client, db, product):
    response = client.post("/reviews", json={
        "product_id": product.id,
        "review_text": "Słuchawki rozpadły się po tygodniu.",
        "original_rating": 1,
        "source": "test",
    })

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "pending"

    saved = db.get(RawReview, body["review_id"])
    assert saved.status == "pending"
    assert saved.original_rating == 1
    assert saved.source == "test"
    # API tylko przyjmuje opinię — analizy jeszcze nie ma (zrobi ją worker).
    assert db.query(SentimentPrediction).count() == 0


def test_post_review_for_unknown_product_returns_404(client, db):
    response = client.post("/reviews", json={"product_id": 999, "review_text": "Nie ma takiego produktu."})

    assert response.status_code == 404
    assert db.query(RawReview).count() == 0


def test_post_review_with_too_short_text_returns_422(client, db, product):
    response = client.post("/reviews", json={"product_id": product.id, "review_text": "ok"})

    assert response.status_code == 422  # walidacja Pydantic: min_length=3
    assert db.query(RawReview).count() == 0


def test_post_review_without_source_uses_default(client, db, product):
    response = client.post("/reviews", json={"product_id": product.id, "review_text": "Bez podanego źródła."})

    saved = db.get(RawReview, response.json()["review_id"])
    assert saved.source == "user_input"
    assert saved.original_rating is None  # sklep bez gwiazdek → NULL


def test_predict_returns_result_without_saving(client, db):
    response = client.post("/sentiment/predict", json={"text": "Słaba jakość."})

    assert response.status_code == 200
    assert response.json()["sentiment_label"] == "Negative"
    assert response.json()["model_version"] == "fake-v0"
    assert db.query(RawReview).count() == 0


def test_health_returns_200_when_database_and_model_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok", "model": "fake-v0"}}


def test_health_returns_503_without_model(client):
    from api.main import app
    app.state.predictor = None  # udajemy, że model się nie wczytał

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["checks"]["model"] == "error"
