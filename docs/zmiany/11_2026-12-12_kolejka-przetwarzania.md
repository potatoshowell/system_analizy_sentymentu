# 11 — Kolejka przetwarzania: API przyjmuje, worker analizuje

Kod wpisany przez autora w trybie nauki (pętla workera i router `/reviews` podane przez Claude'a z objaśnieniem).
Decyzja architektoniczna: `docs/decyzje.md` → „Kolejka przetwarzania w bazie”.

## Problem

`POST /sentiment/analyze-review` w jednym zapytaniu: zapis opinii → model → zapis predykcji → odpowiedź 201.
- klient czekał na model (przy imporcie wielu opinii — każda w kolejce do modelu),
- błąd modelu → `rollback` → **opinia nie zapisana**, klient dostaje 500,
- każda kopia API trzymała model (~500 MB) w pamięci, nawet tylko do przyjmowania danych,
- router odsyłał klientowi treść każdego wyjątku (`detail=f"...{str(e)}"`) — wyciek szczegółów wewnętrznych.

## Projekt (ustalony przez autora w Q&A)

```
                API                worker              worker
opinia ──▶  [pending] ──────▶ [processing] ──┬──▶ [done]     + wiersz w sentiment_predictions
                                             └──▶ [failed]   + error_message
start workera: processing → pending (sprzątanie po awarii)
```
- `processing` — opinia „zarezerwowana” przez workera (pomysł autora).
- Stare opinie w migracji → `done` (mają już predykcje).
- Odpowiedź API: **202 Accepted** — „przyjęto, wynik będzie później”.
- Bez automatycznego ponawiania błędów modelu — przy tym systemie są trwałe (argument autora).

## 1. Migracja `alembic/versions/34697f6a8b77_status_przetwarzania_opinii.py`

`db/models.py`, klasa `RawReview`:
```python
status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # pending, processing, done, failed
error_message: Mapped[str] = mapped_column(Text, nullable=True)  # opis błędu, tylko gdy status = failed
```
Migracja (poprawiona ręcznie):
```python
op.add_column('raw_reviews', sa.Column('status', sa.String(length=20), nullable=True))
op.execute("UPDATE raw_reviews SET status = 'done'")
op.alter_column('raw_reviews', 'status', nullable=False)
op.add_column('raw_reviews', sa.Column('error_message', sa.Text, nullable=True))
op.create_index(op.f('ix_raw_reviews_status'), 'raw_reviews', ['status'], unique=False)
```
- **`done`, nie `pending`** dla starych wierszy: z `pending` worker analizowałby je drugi raz → `unique` na `review_id`
  w `sentiment_predictions` → błąd → poprawne opinie oznaczone jako `failed`.
- **`error_message` jako `Text`, nie `String(255)`:** traceback potrafi mieć tysiące znaków — zapis błędu sam by się wywalił.
- **Indeks na `status`** (w przeciwieństwie do zbędnych indeksów na `id`): worker co sekundę pyta `WHERE status = 'pending'`.
- Pierwsza wersja miała `nullable=False` już w `add_column` — przeszło tylko dlatego, że tabela była pusta. Poprawione;
  edycja wykonanej migracji dopuszczalna, bo była tylko lokalnie (nie wypchnięta), i przepuszczona ponownie `downgrade`/`upgrade`.

## 2. API: `POST /reviews` (202) zamiast `POST /sentiment/analyze-review` (201)

`api/schemas/review.py`:
```python
class ReviewAccepted(BaseModel):
    review_id: int
    status: str
```
`api/routers/reviews.py` (nowy):
```python
router = APIRouter(prefix="/reviews", tags=["Reviews"])

@router.post("", response_model=ReviewAccepted, status_code=status.HTTP_202_ACCEPTED)
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    try:
        review = SentimentService.create_review(db, payload)
    except ProductNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return {"review_id": review.id, "status": review.status}
```
`api/services/sentiment_service.py`:
```python
@staticmethod
def create_review(db: Session, review_data: ReviewCreate) -> RawReview:
    # sprawdzenie, czy produkt istnieje → ProductNotFoundError
    new_review = RawReview(..., source=review_data.source, status="pending")
    db.add(new_review)
    db.commit()
    db.refresh(new_review)
    return new_review
```
- **REST:** adres opisuje zasób (`/reviews`), nie czynność (`/analyze-review`) — po zmianie stara nazwa by kłamała.
- **Brak `Depends(get_model)`** — przyjmowanie opinii nie dotyka modelu.
- **Brak `except Exception` z `str(e)`** — nieprzewidziany błąd → ogólne 500 od FastAPI, szczegóły tylko w logach serwera.
- **Brak `try/rollback` w `create_review`:** jedna operacja — nieudany `commit` niczego nie zapisuje, a `get_db`
  zamyka sesję w `finally`, co cofa niezatwierdzone zmiany. (Pytanie autora: status a transakcja — to dwa różne mechanizmy:
  status to informacja w tabeli, transakcja to „wszystko albo nic” dla zapisów.)
- Usunięte: endpoint `analyze-review`, metoda `process_and_save_review`, nieużywane importy w `routers/sentiment.py`.

## 3. Worker

`api/services/sentiment_service.py`:
```python
@staticmethod
def process_review(db: Session, review: RawReview, predictor: SentimentPredictor) -> None:
    try:
        pred_result = SentimentService.predict_text(review.text, predictor)
        db.add(SentimentPrediction(review_id=review.id, ..., model_version=pred_result["model_version"]))
        review.status = "done"
        db.commit()
    except Exception as e:
        db.rollback()
        review.status = "failed"
        review.error_message = str(e)
        db.commit()
```
- **Jeden `commit` dla predykcji i statusu `done`:** sesja to „koszyk” — `add` i zmiana atrybutu niczego nie wysyłają,
  `commit` zapisuje wszystko naraz albo nic. Przy dwóch commitach awaria pomiędzy nimi dałaby opinię z predykcją,
  ale w `processing` → po restarcie druga analiza → błąd `unique` → fałszywe `failed`.
- **`rollback` w `except`:** w koszyku leży niezapisana predykcja; bez `rollback` drugi `commit` próbowałby zapisać ją
  ponownie (albo SQLAlchemy odmówi: `PendingRollbackError`).

`config.py`: `worker_poll_seconds: float = 1.0` (+ `WORKER_POLL_SECONDS` w `.env` / `.env.example`) —
pętla bez przerwy zajęłaby cały rdzeń i zasypała bazę zapytaniami.

`worker/main.py` (nowy) — najważniejsze elementy:
```python
def reset_stuck_reviews() -> None:
    # UPDATE raw_reviews SET status='pending' WHERE status='processing'

def claim_next_review(db) -> RawReview | None:
    review = (db.query(RawReview).filter(RawReview.status == "pending")
              .order_by(RawReview.id).with_for_update(skip_locked=True).first())
    if review is not None:
        review.status = "processing"
        db.commit()
    return review

def run() -> None:
    predictor = SentimentPredictor(model_path=settings.model_path)   # fail fast
    reset_stuck_reviews()
    db_down = False
    while True:
        try:
            with SessionLocal() as db:
                review = claim_next_review(db)
                if db_down: logger.info("Połączenie z bazą danych przywrócone."); db_down = False
                if review is None: time.sleep(...); continue
                SentimentService.process_review(db, review, predictor)
        except OperationalError:
            if not db_down: logger.warning("Błąd bazy danych, ponawiam za chwilę."); db_down = True
            time.sleep(...)
        except Exception:
            logger.exception("Błąd workera, ponawiam za chwilę.")
            time.sleep(...)
```
- **`with_for_update(skip_locked=True)`** → SQL `SELECT ... FOR UPDATE SKIP LOCKED`: wiersz zablokowany do końca transakcji,
  inny worker go pomija zamiast czekać. Kilka workerów naraz nigdy nie weźmie tej samej opinii.
- **`reset_stuck_reviews` przy starcie:** worker przerwany w trakcie (Ctrl+C, awaria) zostawiłby opinię na zawsze w `processing`.
- **`except OperationalError` przed `except Exception`:** Python wchodzi w pierwszy pasujący `except`;
  `Exception` złapałby wszystko i blok szczegółowy byłby martwym kodem. Zasada: od szczegółowego do ogólnego.
- **`logger.warning` (bez tracebacku) dla awarii bazy, `logger.exception` (z tracebackiem) dla reszty:** błąd przewidywalny —
  wiemy, co robić (czekać); pełny ślad co sekundę zasypywał terminal (obserwacja autora).
- **Flaga `db_down`:** ostrzeżenie raz przy utracie połączenia, informacja raz przy powrocie (obserwacja autora:
  „po ponownym uruchomieniu nie pisze, że działa”). Sprawdzenie po `claim_next_review`, bo dopiero udane zapytanie
  dowodzi, że połączenie wróciło — samo otwarcie sesji jeszcze nie łączy się z bazą.

## Jak sprawdzić
```powershell
uvicorn api.main:app --reload      # terminal 1
python -m worker.main              # terminal 2 → "Worker gotowy, czekam na opinie."
```
1. `/docs` → `POST /reviews` → **202** `pending`; worker: `Opinia N: done`; w bazie predykcja.
2. Worker zatrzymany → 3× `POST /reviews` → wszystkie `pending` (nic nie przepada) → start workera → wszystkie `done`.
3. `docker compose stop` przy działającym workerze → jedna linijka ostrzeżenia, worker żyje;
   `docker compose start` → „Połączenie z bazą danych przywrócone.”, dalsza praca bez restartu.

Wykonane przez autora 2026-12-12.

## Znane ograniczenia
- Symulator (`ingestion/replay.py`) wysyła jeszcze na stary adres — następny krok.
- Opinie `failed` nie mają jeszcze sposobu ponownego wysłania do kolejki (np. przycisk w panelu) — tydzień 7/8.
- Worker importuje `SentimentService` z pakietu `api` — przy rozbudowie warto przenieść logikę do wspólnego modułu.

## Własnymi słowami (autor)

_Np.: po co kolejka, co znaczy każdy status i co się dzieje, gdy padnie worker albo baza._
Kolejkę mamy po to, żeby nie zabić całej pamięci za jednym zamachem np. 1000-ca opinii. Mamy teraz odzielnie zapis nowej opinii oraz jej processowanie. Statusy zapisu 202 - w trakcie przetwarzania(worker ma to zrobić), 500 - nieudany. Takrze nasz worker teraz nie musi byćuruchamiany ponownie: gdy baza pada - dostajemy komunikaz o rozłączeniu, gdy wstaje - worker kontynuje swą działalność.

