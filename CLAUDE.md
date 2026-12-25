# System analizy sentymentu opinii e-commerce

Projekt na **pracę inżynierską** pt. „System analizy sentymentu opinii użytkowników z dashboardem analitycznym”
(Inżynieria Oprogramowania, studia I stopnia). Termin oddania: ok. początek marca 2027.
Kontekst do pisania pracy (w Wordzie): [docs/kontekst_pracy.md](docs/kontekst_pracy.md) — aktualizuj tabelę „Stan realizacji” po każdej ukończonej funkcji.
Promotor: nacisk na **inżynierię oprogramowania**, nie na badania AI. Model ML to jeden z komponentów, nie temat główny.

Pozycjonowanie: narzędzie dla sprzedawcy / menedżera produktu, które na własnym serwerze (RODO, brak kosztów API)
analizuje polskie opinie o produktach i samo alarmuje o problemach z jakością.

## Zasady współpracy

- Komunikacja po polsku.
- **Tryb nauki (od 2026-12-07):** Claude nie zmienia kodu sam. Tłumaczy cel i pojęcia, daje kod małymi porcjami z opisem, autor sam go wpisuje i uruchamia, Claude robi przegląd. Proste rzeczy — najpierw zadanie lub podpowiedź, nie gotowiec. Commit i push robi autor. Wyjątek: autor wprost prosi „zrób to za mnie”.
- Każdą zmianę w kodzie dokumentuj w `docs/zmiany/NN_RRRR-MM-DD_krotka-nazwa.md` (NN — kolejny numer, dwie cyfry) z sekcjami: **Problem**, **Stary kod** (z plikiem i liniami), **Nowy kod**, **Dlaczego tak**, **Jak sprawdzić**. W czacie tylko krótkie podsumowanie + link do pliku. Drobiazgi (zmiana nazwy, nieużywany import) — jedna linijka w zbiorczym pliku dnia. Autor musi rozumieć cały kod na obronie.
- Nie przytakuj: jeśli pomysł autora jest słaby, powiedz wprost i zaproponuj lepszy.
- Ważne decyzje architektoniczne dopisuj do [docs/decyzje.md](docs/decyzje.md) (przydadzą się przy pisaniu pracy).
- Postęp odhaczaj w [docs/PLAN.md](docs/PLAN.md).
- Nie commituj `.env`, `.venv/`, `models/`, checkpointów.

## Architektura

```
ingestion/ (symulator)  →  api/ (FastAPI, zapis "pending")  →  db/ (PostgreSQL, tabela = kolejka)  →  dashboard/ (Streamlit)
                                                                    ↕
                                                     worker/ (model z ml/, pending → done/failed)
```

- `worker/main.py` — pętla: bierze najstarszą opinię `pending` (`FOR UPDATE SKIP LOCKED`), ustawia `processing`, analizuje modelem, zapisuje predykcję i `done` (błąd → `failed` + `error_message`). Przy starcie przywraca `processing` → `pending`. Statusy: `pending` → `processing` → `done` / `failed`.

- `api/` — FastAPI: `routers/sentiment.py` (`POST /sentiment/predict` — wynik od razu, bez zapisu), `routers/reviews.py` (`POST /reviews` — zapis ze statusem `pending`, odpowiedź 202), `routers/webhooks.py` (`POST /webhooks/{source_name}` — opinia w formacie sklepu, tłumaczona adapterem, 202/404/422; duplikat — ten sam `external_id` z tego samego źródła — 200 z istniejącą opinią), `routers/imports.py` (`POST /imports/{source_name}` — plik CSV przez adapter; 200 z `accepted` + `rejected` [numer wiersza, powód] + `duplicates` [numery wierszy], 400 zły plik), `routers/health.py` (`GET /health`), `services/`, `schemas/` (Pydantic), `dependencies.py` (sesja DB, `get_model` z `app.state`). Model wczytywany raz przy starcie w `lifespan` (`main.py`).
- `api/services/import_service.py` — `read_csv` (UTF-8 z BOM, separator `,`/`;` przez `csv.Sniffer`, pusta komórka → `None`) i `import_reviews` (`try` wewnątrz pętli: zły wiersz nie przerywa importu).
- `sources/` — wzorzec Adapter (używany przez webhook i import CSV): `base.py` (interfejs `ReviewSource.to_review`), adaptery `shop_a.py`, `shop_b.py`, `registry.py` (nazwa → adapter). Nowe źródło = nowy plik + wpis w `SOURCES`.
- `ml/` — `inference.py` (klasa `SentimentPredictor`), `train.py` (fine-tuning `allegro/herbert-base-cased` na `allegro/klej-allegro-reviews`, 3 klasy: oceny 1–2 Negative, 3 Neutral, 4–5 Positive).
- `models/herbert-sentiment-v1/` — wytrenowany model (nie w repo, ~500 MB).
- `db/` — `models.py` (SQLAlchemy: `products`, `staging_reviews`, `raw_reviews`, `sentiment_predictions`), `session.py`, `init_db.py`, `seed/seed_data.py`.
- `alembic/` — migracje schematu (`versions/`). Schemat zmieniają **tylko** migracje (`alembic revision --autogenerate -m "..."`, potem `alembic upgrade head`), nie `create_all`. `env.py` bierze adres bazy z `config.py`.
- `ingestion/` — `scheduler.py` (APScheduler) co N s woła `replay.py`, który bierze najstarszy nieprzetworzony rekord ze `staging_reviews` i wysyła go na `POST /reviews`. `202` lub `4xx` → rekord oznaczony (4xx = pominięty, log); `5xx` / brak połączenia → ponowienie w następnym cyklu.
- `dashboard/` — Streamlit: `app.py` + strony `pages/` (Overview, Products, MLOps); wspólne połączenie z bazą w `database.py`.
- `config.py` — **jedyne** źródło ustawień (`pydantic-settings`, czyta `.env`). Nowe ustawienia dodawaj tutaj, nie przez `os.getenv`.

## Uruchomienie całości w Dockerze

```powershell
docker compose up -d --build         # db → seed (migracje + dane, kończy się) → api, worker, scheduler, dashboard
docker compose ps -a                 # seed: Exited (0), reszta: Up
docker compose logs -f scheduler worker
```
Jeden obraz (`Dockerfile`) dla wszystkich usług, różnią się `command`. Model z `./models` jako wolumen `ro`. Adresy między kontenerami to nazwy usług (`db:5432`, `api:8000`). Po zmianie kodu konieczne `--build`.

## Uruchomienie lokalne, do pracy nad kodem (Windows, PowerShell)

Wszystko uruchamiaj **z folderu `projekt/`** i przez `python -m ...` (importy i ścieżki są względne).

```powershell
.\.venv\Scripts\Activate.ps1
docker compose up -d db              # tylko baza: PostgreSQL na porcie 5433 (postgres / postgrespassword, baza sentiment_db)
python -m db.seed.seed_data          # uruchamia migracje Alembic i wgrywa 200 opinii; gdy dane już są — nic nie robi
                                     # reset demo: --force (USUWA wszystkie dane), liczba opinii: --limit N
uvicorn api.main:app --reload        # terminal 1 — http://127.0.0.1:8000/docs
python -m worker.main                # terminal 2 — analizuje opinie z kolejki
python -m ingestion.scheduler        # terminal 3 — dopiero gdy API działa
python -m streamlit run dashboard/app.py   # terminal 4 — http://localhost:8501 (musi być `python -m`)
```

Testy: `python -m pytest -v` (potrzebny działający Docker). Działają na osobnej bazie `sentiment_test` (tworzy się sama, czyszczona przed każdym testem); model zastępuje `tests/fakes.py:FakePredictor`.
Linter: `ruff check .` (konfiguracja w `ruff.toml`). CI (GitHub Actions) przy każdym pushu uruchamia linter, a potem testy.

Dane przetrwają restart (wolumen Dockera `postgres_data`). Pełne wyczyszczenie: `docker compose down -v`.
