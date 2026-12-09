# 08 — Zapis oceny, źródła i wersji modelu (migracja nr 2)

Kod wpisany przez autora w trybie nauki.

## Problem

API przyjmowało `original_rating` i `source` (schemat `ReviewCreate`) i liczyło `model_version`,
ale nic z tego nie trafiało do bazy:
- serwis tworzył `RawReview(product_id=..., text=...)` — pozostałe pola **ignorował** (brak błędu: nieużycie pola nie jest błędem — *ciche gubienie danych*),
- tabele nie miały takich kolumn,
- router odsyłał `"original_rating": payload.original_rating`, czyli to, co dostał, a nie to, co zapisał — z zewnątrz wyglądało, jakby ocena była zapisana.

Bez oceny w bazie niemożliwa jest planowana funkcja „rozbieżności: gwiazdki vs werdykt modelu”.

## Stary kod (`db/models.py`)
```python
class RawReview(Base):
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: ...
    text: ...
    created_at: ...

class SentimentPrediction(Base):
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    review_id: ...
    label: ...
```
(`index=True` przy `id` we wszystkich czterech klasach.)

## Nowy kod (`db/models.py`)
```python
class RawReview(Base):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ...
    original_rating: Mapped[int] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)

class SentimentPrediction(Base):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ...
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
```

## Migracja `alembic/versions/50b37650d383_ocena_zrodlo_i_wersja_modelu.py`

Wygenerowana: `alembic revision --autogenerate -m "ocena, zrodlo i wersja modelu"`, `down_revision = '95e06ebc10a2'`.

Autogenerate dał `add_column(..., nullable=False)` dla `source` i `model_version` — **poprawione ręcznie**:
```python
op.add_column('raw_reviews', sa.Column('source', sa.String(length=50), nullable=True))
op.execute("UPDATE raw_reviews SET source = 'simulator_replay'")
op.alter_column('raw_reviews', 'source', nullable=False)

op.add_column('sentiment_predictions', sa.Column('model_version', sa.String(length=50), nullable=True))
op.execute("UPDATE sentiment_predictions SET model_version = 'herbert-v1.0'")
op.alter_column('sentiment_predictions', 'model_version', nullable=False)
```
Plus 4× `drop_index` zbędnych indeksów na `id`.

## Dlaczego tak

- **`original_rating` — `nullable=True`:** nie każdy sklep zbiera gwiazdki; `NULL` = „brak oceny” (prawidłowa wartość).
  Przeliczanie innych skal (1–10, kciuki) na 1–5 to zadanie adaptera źródła (tydzień 4), nie bazy.
- **`source`, `model_version` — `nullable=False`:** każda opinia ma jakieś źródło, każda predykcja — jakiś model.
- **Trzy kroki zamiast jednego `NOT NULL`:** PostgreSQL nie doda kolumny `NOT NULL` do tabeli z wierszami (co wpisać w stare?).
  Wzorzec: dodaj jako pustą → wypełnij (`UPDATE`) → ustaw `NOT NULL`. Migracja musi działać na **każdej** bazie, nie tylko na pustej.
- **Wartości dla starych wierszy:** wszystkie dotychczasowe opinie pochodzą z symulatora (`simulator_replay` — ta sama wartość,
  którą wysyła `ingestion/replay.py`), wszystkie predykcje zrobił jedyny model (`herbert-v1.0`).
  Autogenerate tego nie wie — widzi strukturę, nie znaczenie danych.
- **Bez `default="user_input"` w modelu:** domyślne źródło ma już `ReviewCreate`; dwie wartości domyślne = dwa źródła prawdy.
  Do tego `default` w SQLAlchemy działa tylko w Pythonie — PostgreSQL o nim nie wie, więc i tak nie wypełniłby starych wierszy.
- **Usunięte `index=True` przy `id`:** klucz główny w PostgreSQL ma indeks automatycznie; drugi to strata miejsca i czasu zapisu.
- **`downgrade()`** usuwa kolumny i przywraca indeksy. Uwaga: dane z usuniętych kolumn **przepadają** — ponowny `upgrade`
  wpisze wartości z `UPDATE`, nie oryginalne. Downgrade cofa schemat, nie dane; przed migracją na produkcji robi się kopię bazy.

## Jak sprawdzić
```powershell
alembic upgrade head      # alembic current → 50b37650d383 (head); w DBeaverze nowe kolumny
alembic downgrade -1      # → 95e06ebc10a2; kolumny znikają, staging_reviews nadal ma 200 wierszy
alembic upgrade head      # kolumny wracają
```
Wykonane przez autora 2026-12-09 — migracja odwracalna.

## Serwis i router

### Stary kod
`api/services/sentiment_service.py`:
```python
new_review = RawReview(
    product_id=review_data.product_id,
    text=review_data.review_text
)
...
new_prediction = SentimentPrediction(
    review_id=new_review.id,
    label=pred_result["sentiment_label"],
    confidence_score=pred_result["confidence_score"],
    execution_time_ms=pred_result["execution_time_ms"]
)
```
`api/routers/sentiment.py`, linia 45: `"original_rating": payload.original_rating,`

### Nowy kod
```python
new_review = RawReview(
    product_id=review_data.product_id,
    text=review_data.review_text,
    original_rating = review_data.original_rating,
    source = review_data.source
)
...
new_prediction = SentimentPrediction(
    ...,
    model_version=pred_result["model_version"]
)
```
Router: `"original_rating": raw_review.original_rating,` — wartość z zapisanego obiektu, nie echo żądania.

### Jak sprawdzić
API + `python -m ingestion.scheduler`, potem w bazie:
```sql
select r.id, r.original_rating, r.source, p.label, p.model_version
from raw_reviews r left join sentiment_predictions p on p.review_id = r.id
order by r.id desc limit 5;
```
Wynik 2026-12-09: wszystkie pola wypełnione (`simulator_replay`, `herbert-v1.0`). Ciekawostka: opinia nr 3 ma 2 gwiazdki,
a model ocenił ją jako `Positive` — pierwsza wykryta **rozbieżność** (przyszła funkcja z tygodnia 8).

## Własnymi słowami (autor)

_Np.: po co ręczna poprawka w migracji i co dzieje się z danymi przy downgrade._
