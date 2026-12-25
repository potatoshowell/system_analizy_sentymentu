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


def test_duplicate_returns_200_and_existing_review(client, db, product):
    payload = {
        "id_opinii": "58213",
        "produkt": product.id,
        "komentarz": "Super słuchawki!",
        "gwiazdki": 5,
    }

    first = client.post("/webhooks/shop_b", json=payload)
    second = client.post("/webhooks/shop_b", json=payload)  # sklep nie dostał odpowiedzi i ponawia

    assert first.status_code == 202
    assert second.status_code == 200
    assert second.json()["review_id"] == first.json()["review_id"]
    assert db.query(RawReview).count() == 1


def test_same_number_in_different_shops_is_not_duplicate(client, db, product):
    response_a = client.post("/webhooks/shop_a", json={
        "external_id": "100",
        "product_id": product.id,
        "review_text": "Super słuchawki!",
        "original_rating": 5,
    })
    response_b = client.post("/webhooks/shop_b", json={
        "id_opinii": "100",
        "produkt": product.id,
        "komentarz": "Słabe słuchawki.",
        "gwiazdki": 2,
    })

    assert response_a.status_code == 202
    assert response_b.status_code == 202
    assert db.query(RawReview).count() == 2
