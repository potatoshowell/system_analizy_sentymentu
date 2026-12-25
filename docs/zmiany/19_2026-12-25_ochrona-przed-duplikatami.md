# 19. Ochrona przed duplikatami opinii (webhook i import CSV)

## Problem

Sklep, który wysłał opinię webhookiem i nie dostał odpowiedzi (np. zerwane połączenie), wysyła ją ponownie.
Sprzedawca może też wgrać ten sam plik CSV dwa razy. W obu przypadkach ta sama opinia zapisywała się
w bazie kilka razy, a statystyki na dashboardzie i przyszłe alerty liczyłyby ją podwójnie.
Przy testach webhooka powstały w ten sposób opinie 207 i 208 (notatka 17).

Porównywanie treści z każdą opinią w bazie byłoby wolne i zawodne (dwóch klientów może napisać „Super!”).
Sklepy nadają jednak każdej opinii własny numer, i na nim oparta jest ochrona.

## Stary kod

- `db/models.py`, klasa `RawReview`: brak kolumny na numer opinii ze sklepu.
- `api/schemas/review.py`, `ReviewCreate`: brak pola na numer.
- `sources/shop_a.py`, `sources/shop_b.py`: numer z danych sklepu był pomijany.
- `api/services/sentiment_service.py`, `create_review` zapisywała zawsze i zwracała samą opinię:
  ```python
  def create_review(db: Session, review_data: ReviewCreate) -> RawReview:
      ...
      return new_review
  ```
- `api/routers/webhooks.py`: zawsze `202`.
- `api/services/import_service.py`: każdy zapisany wiersz liczony jako `accepted`.

## Nowy kod

**Baza** (`db/models.py`, migracja `alembic/versions/71d287db50af_numer_opinii_ze_sklepu.py`):
```python
external_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

__table_args__ = (
    UniqueConstraint('source', 'external_id', name='uq_raw_reviews_source_external_id'),
)
```

**Schemat** (`api/schemas/review.py`):
```python
external_id: Optional[str] = Field(
    None,
    max_length=100,
    coerce_numbers_to_str=True,
    description="Numer opinii w systemie sklepu; chroni przed podwójnym zapisem",)
```

**Adaptery:** sklep A `external_id=raw.get("external_id")`, sklep B `external_id=raw.get("id_opinii")`.

**Serwis** (`api/services/sentiment_service.py`, `create_review`):
```python
def create_review(db: Session, review_data: ReviewCreate) -> tuple[RawReview, bool]:
    ...
    # 1. Duplikat: ten sam sklep wysłał już opinię o tym numerze
    if review_data.external_id is not None:
        existing = db.query(RawReview).filter(
            RawReview.source == review_data.source,
            RawReview.external_id == review_data.external_id,
        ).first()
        if existing:
            return existing, False
    # 2. Zapis ...
    return new_review, True
```

**Webhook** (`api/routers/webhooks.py`): parametr `response: Response`, a przy duplikacie
`response.status_code = status.HTTP_200_OK` (nowa opinia nadal `202`).

**Import CSV** (`api/services/import_service.py`): trzecia lista w raporcie:
```python
_, created = SentimentService.create_review(db, review_data)
if created:
    accepted += 1
else:
    duplicates.append(row_number)
...
return {"accepted": accepted, "rejected": rejected, "duplicates": duplicates}
```

`api/routers/reviews.py`: tylko rozpakowanie `review, created = ...` (endpoint dla opinii bez numeru).

## Dlaczego tak

- **Numer nadany przez sklep, nie treść:** porównanie po indeksie jest natychmiastowe, a treść nie identyfikuje opinii.
- **Para `(source, external_id)`, a nie sam numer:** numer 100 w sklepie A i numer 100 w sklepie B to różne opinie.
- **`nullable=True`:** symulator i `POST /reviews` nie mają numeru. PostgreSQL traktuje każdy `NULL` jako różny,
  więc ograniczenie nie blokuje opinii bez numeru.
- **Dwie warstwy:** sprawdzenie w serwisie daje czytelną odpowiedź, a `UniqueConstraint` w bazie jest ostatnią
  linią obrony (i od razu tworzy indeks, dzięki któremu wyszukiwanie jest szybkie).
- **`coerce_numbers_to_str=True`:** sklep może wysłać numer jako liczbę `58213`; bez tej opcji Pydantic odrzuca ją jako „nie tekst”.
- **Duplikat → `200` z numerem istniejącej opinii, a nie błąd `409`:** sklep wysyła drugi raz, bo nie dostał odpowiedzi.
  Odpowiedź „sukces, oto numer” mówi mu, że opinia jest bezpieczna, i nie wymaga specjalnej obsługi błędu.
  Ta sama prośba wysłana dwa razy daje ten sam efekt — to **idempotencja**. Status opinii (`pending` / `done`)
  nie ma tu znaczenia: to wewnętrzna sprawa systemu.
- **`create_review` zwraca `(opinia, czy_nowa)`:** router musi wiedzieć, czy wysłać `202` czy `200`,
  a import — czy policzyć wiersz jako przyjęty czy powtórzony. Logika duplikatu jest w jednym miejscu (serwis),
  a nie powielona w dwóch routerach.
- **`if created` wewnątrz `try` w imporcie:** wykona się tylko wtedy, gdy zapis przeszedł bez wyjątku.
  Poza `try` po błędnym wierszu zmienna `created` byłaby niezdefiniowana (pierwszy wiersz → 500)
  albo miała wartość z poprzedniego wiersza.
- **Duplikaty osobno od `rejected`:** powtórzony wiersz to nie błąd w danych; sprzedawca nie ma nic do poprawienia.

### Znane ograniczenie

Dwie identyczne prośby w tej samej chwili: obie nie znajdą duplikatu, obie spróbują zapisu, baza odrzuci drugą
(`IntegrityError`), a API zwróci `500`. Dane pozostają poprawne (jedna opinia), tylko odpowiedź jest nieczytelna.
Zdarza się bardzo rzadko; świadomie nieobsłużone.

## Jak sprawdzić

```powershell
python -m pytest tests/test_webhooks.py tests/test_imports.py -v
```
Nowe testy:
- `test_duplicate_returns_200_and_existing_review` — ta sama opinia dwa razy: `202`, potem `200`, ten sam `review_id`, w bazie 1 opinia.
- `test_same_number_in_different_shops_is_not_duplicate` — numer `100` w sklepie A i B: obie `202`, w bazie 2 opinie.
- `test_same_file_twice_reports_duplicates` — ten sam CSV dwa razy: `accepted 2`, potem `accepted 0, duplicates [2, 3]`.

Ręcznie w `/docs`: wyślij na `POST /webhooks/shop_b` dwa razy
`{"id_opinii": "1", "produkt": 1, "komentarz": "Test duplikatu", "gwiazdki": 4}`.

Wynik: 27 testów przechodzi, `ruff check .` i `alembic check` bez uwag.

## Własnymi słowami (autor)

