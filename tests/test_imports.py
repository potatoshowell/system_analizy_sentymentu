"""Testy INTEGRACYJNE importu CSV: różne warianty pliku, prawdziwa baza testowa."""
from db.models import RawReview


def upload(client, content: bytes, source_name: str = "shop_b"):
    """Wysyła plik CSV na endpoint importu, tak jak przycisk „Choose File” w /docs."""
    return client.post(f"/imports/{source_name}", files={"file": ("opinie.csv", content, "text/csv")})


def test_good_rows_are_saved_and_bad_rows_reported(client, db, product):
    content = (
        "produkt,komentarz,gwiazdki\n"
        f"{product.id},Super słuchawki!,5\n"
        "999,Fajne,4\n"
        f"{product.id},Kiepskie,9\n"
        f"{product.id},Bez gwiazdek,\n"
    ).encode()

    response = upload(client, content)

    assert response.status_code == 200
    body = response.json()
    assert body["accepted"] == 2
    # Numery wierszy jak w Excelu: wiersz 1 to nagłówek.
    assert [r["row"] for r in body["rejected"]] == [3, 4]
    assert "999" in body["rejected"][0]["reason"]
    assert "original_rating" in body["rejected"][1]["reason"]

    saved = db.query(RawReview).order_by(RawReview.id).all()
    assert [r.text for r in saved] == ["Super słuchawki!", "Bez gwiazdek"]
    assert saved[1].original_rating is None  # pusta komórka → brak oceny
    assert all(r.source == "shop_b" and r.status == "pending" for r in saved)


def test_same_file_twice_reports_duplicates(client, db, product):
    content = (
        "id_opinii,produkt,komentarz,gwiazdki\n"
        f"A-1,{product.id},Świetny produkt,5\n"
        f"A-2,{product.id},Słaba bateria,2\n"
    ).encode("utf-8")

    first = upload(client, content)
    second = upload(client, content)  # ktoś wgrał ten sam eksport drugi raz

    assert first.status_code == 200
    assert first.json() == {"accepted": 2, "rejected": [], "duplicates": []}
    assert second.status_code == 200
    assert second.json() == {"accepted": 0, "rejected": [], "duplicates": [2, 3]}
    assert db.query(RawReview).count() == 2


def test_excel_file_with_semicolons_and_bom_is_read(client, db, product):
    # Polski Excel, „CSV UTF-8”: niewidoczny znak BOM na początku, średnik jako separator.
    content = f"\ufeffprodukt;komentarz;gwiazdki\r\n{product.id};Świetne, naprawdę;5\r\n".encode()

    response = upload(client, content)

    assert response.status_code == 200
    assert response.json() == {"accepted": 1, "rejected": [], "duplicates": []}
    # Przecinek w treści nie rozbił kolumn, bo separatorem jest średnik.
    assert db.query(RawReview).one().text == "Świetne, naprawdę"


def test_file_not_in_utf8_returns_400(client, db, product):
    # Polski Excel, zwykłe „CSV”: kodowanie Windows-1250.
    content = f"produkt;komentarz;gwiazdki\r\n{product.id};Świetne;5\r\n".encode("cp1250")

    response = upload(client, content)

    assert response.status_code == 400
    assert "UTF-8" in response.json()["detail"]
    assert db.query(RawReview).count() == 0


def test_empty_file_returns_400(client, db):
    response = upload(client, b"")

    assert response.status_code == 400
    assert db.query(RawReview).count() == 0


def test_unknown_source_returns_404(client, db, product):
    response = upload(client, f"produkt,komentarz,gwiazdki\n{product.id},Super!,5\n".encode(), source_name="shop_x")

    assert response.status_code == 404
    assert db.query(RawReview).count() == 0
