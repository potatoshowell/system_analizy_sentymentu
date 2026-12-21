"""Testy INTEGRACYJNE webhooka: różne formaty sklepów, prawdziwa baza testowa."""
from db.models import RawReview


def test_shop_b_review_is_translated_and_saved(client, db, product):
    response = client.post("/webhooks/shop_b", json={
        "produkt": product.id,
        "komentarz": "Super słuchawki!",
        "gwiazdki": 5,
    })

    assert response.status_code == 202
    saved = db.get(RawReview, response.json()["review_id"])
    assert saved.text == "Super słuchawki!"
    assert saved.original_rating == 5
    assert saved.source == "shop_b"


def test_unknown_shop_returns_404(client, db, product):
    response = client.post("/webhooks/shop_x", json={
        "produkt": product.id,
        "komentarz": "Super słuchawki!",
        "gwiazdki": 5,
    })

    assert response.status_code == 404
    assert "Nieznane źródło" in response.json()["detail"]
    assert db.query(RawReview).count() == 0


def test_shop_b_invalid_data_returns_422(client, db, product):
    response = client.post("/webhooks/shop_b", json={
        "produkt": product.id,
        "komentarz": "Super słuchawki!",
        "gwiazdki": 9,
    })

    assert response.status_code == 422
    assert db.query(RawReview).count() == 0