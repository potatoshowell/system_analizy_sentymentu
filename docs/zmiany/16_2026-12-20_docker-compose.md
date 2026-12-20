# 16. Cały system w Docker Compose

## Problem

W Dockerze działała tylko baza. Żeby uruchomić system, trzeba było mieć Pythona 3.10, venv z bibliotekami, ręcznie puścić seed i otworzyć 4 terminale (API, worker, scheduler, dashboard). Na innym komputerze, np. u promotora, łatwo o pominięty krok albo inną wersję narzędzia.

## Stary kod

- `docker-compose.yml`: jedna usługa `db`, bez `healthcheck`.
- Brak `Dockerfile`, `.dockerignore` i `.gitattributes`.

## Nowy kod

**`Dockerfile`**: jeden obraz dla wszystkich usług w Pythonie.
```dockerfile
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir pip==26.3
RUN pip install --no-cache-dir torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**`docker-compose.yml`**: 6 usług.

| Usługa | Co robi | Czeka na | Port na komputerze |
|---|---|---|---|
| `db` | PostgreSQL, z `healthcheck` (`pg_isready`) | — | 5433 |
| `seed` | migracje + dane testowe, potem się kończy | `db`: `service_healthy` | — |
| `api` | przyjmuje opinie | `seed`: `service_completed_successfully` | 8000 |
| `worker` | analizuje opinie modelem | jak wyżej | — |
| `scheduler` | symuluje sklep, wysyła opinie do API | jak wyżej | — |
| `dashboard` | Streamlit | jak wyżej | 8501 |

**`.dockerignore`**: do obrazu nie trafiają `.env`, środowiska `.venv`, `models/`, `.git/`, testy ani dokumentacja.

**`.gitattributes`**: pliki tekstowe w repozytorium zawsze z końcem linii `LF`.

## Dlaczego tak

- **Jeden obraz, różne komendy (`command`)**: usługi mają wspólny kod i biblioteki. Jeden obraz buduje się raz i wszędzie ma te same wersje.
- **Adresy to nazwy usług** (`db:5432`, `http://api:8000`): w kontenerze `127.0.0.1` oznacza ten sam kontener, a nie komputer. Kod się nie zmienił, bo adresy pochodzą z `config.py`, a Compose nadpisuje je zmiennymi środowiskowymi.
- **`--host 0.0.0.0`**: przy domyślnym `127.0.0.1` serwer przyjmowałby połączenia tylko z wnętrza własnego kontenera.
- **Model jako wolumen tylko do odczytu** (`./models:/models:ro`): obraz jest mniejszy o ~500 MB, a model można podmienić bez budowania obrazu. Dostają go tylko `api` i `worker`.
- **`requirements.txt` kopiowany przed kodem**: Docker zapamiętuje warstwy, więc zmiana w kodzie nie powoduje ponownej instalacji bibliotek.
- **torch w wersji CPU**: wersja domyślna na Linuksie dociąga biblioteki CUDA dla kart graficznych, których kontener nie używa.
- **`service_healthy` dla bazy, `service_completed_successfully` dla seeda**: baza działa cały czas, więc pytamy, czy jest gotowa. Seed wykonuje się raz, więc czekamy, aż skończy z kodem 0.

## Napotkane błędy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| Budowanie: `No matching distribution found for flit_core` | stary pip 23.0.1 w obrazie odrzucił poprawną paczkę i próbował budować ją ze źródeł | `pip==26.3` przed instalacją torcha |
| `volumes.postgres_data must be a mapping or null` | przypadkowy tekst po `postgres_data:` | po dwukropku zostaje pusto |
| Scheduler: `Exited (1)`, brak nowych opinii | moduł `ingestion.scheduler.main` nie istnieje | `ingestion.scheduler` (plik `ingestion/scheduler.py`) |
| `services.db.seed false schema` | `seed` wcięty pod `db` | wcięcie 2 spacje, obok `db` |

## Jak sprawdzić

Potrzebny jest Docker i folder `models/herbert-sentiment-v1` (nie ma go w repozytorium, trzeba go skopiować osobno).

```powershell
docker compose up -d --build
docker compose ps -a                      # seed: Exited (0), pozostałe 5: Up
docker compose logs -f scheduler worker   # wysłana opinia, potem "Opinia N: done"
```
- http://127.0.0.1:8000/health: baza `ok` i wersja modelu
- http://127.0.0.1:8501: dashboard, liczba opinii rośnie

Start od zera sprawdzony na osobnej pustej bazie `sentiment_fresh`: seed wykonał migracje i dodał 200 opinii. Pełne uruchomienie na innym komputerze nie było jeszcze sprawdzane.

**Uwaga:** kod jest skopiowany do obrazu. Po zmianie w kodzie trzeba użyć `docker compose up -d --build`, inaczej kontenery działają na starej wersji.

## Własnymi słowami (autor)

<!-- uzupełnij -->
