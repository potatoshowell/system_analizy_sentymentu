# Jedna konfiguracja systemu (`config.py`) + usunięcie zdublowanego `get_db`

## Problem
Ustawienia były czytane w **9 plikach**, z **3 źródeł** (`.env`, `ingestion/config.yaml`, wartości wpisane w kod),
i częściowo sobie przeczyły:

| Ustawienie | Gdzie | Problem |
|---|---|---|
| adres bazy | `db/session.py`, `dashboard/app.py`, 3 strony dashboardu | 4 różne wartości domyślne; w `app.py` błędne dane logowania `user:password` |
| interwał symulatora | `.env` (10 s) i `config.yaml` (5 s) | działała wartość z YAML, a `.env` był mylący |
| adres API | `.env` i `config.yaml` | `.env` nieużywany |
| `BATCH_SIZE=16` | `.env` | nigdzie nieużywany |
| ścieżka modelu | `api/dependencies.py`: `./models/...` | liczona od folderu uruchomienia — działała tylko przy starcie z `projekt/` |
| ścieżki treningu | `ml/train.py`: `./models/...` | j.w. — dlatego checkpointy wylądowały kiedyś w `ml/models/` |

Do tego funkcja `get_db` była zdefiniowana dwa razy (`db/session.py` i `api/dependencies.py`) — używana była tylko ta z `api/`.

## Nowy kod — `config.py` (nowy plik w głównym folderze)
```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",   # .env znajdowany zawsze, niezależnie od folderu uruchomienia
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql://postgres:postgrespassword@127.0.0.1:5433/sentiment_db"
    model_path: Path = PROJECT_ROOT / "models" / "herbert-sentiment-v1"
    model_version: str = "herbert-v1.0"
    api_url: str = "http://127.0.0.1:8000"
    api_timeout_seconds: float = 10
    ingestion_interval_seconds: int = 5
    ingestion_batch_size: int = 1

    @field_validator("model_path")
    @classmethod
    def resolve_relative_to_project(cls, path: Path) -> Path:
        return path if path.is_absolute() else PROJECT_ROOT / path

settings = Settings()
```
Każdy moduł robi teraz po prostu `from config import settings` i czyta np. `settings.database_url`.

**Kolejność ważności:** zmienna środowiskowa systemu > plik `.env` > wartość domyślna w `config.py`.
(Przyda się w tygodniu 3 — Docker przekazuje ustawienia właśnie przez zmienne środowiskowe.)

## Zmiany w poszczególnych plikach

### `db/session.py`
Stary:
```python
from dotenv import load_dotenv
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgrespassword@localhost:5433/sentiment_db")
engine = create_engine(DATABASE_URL, echo=False)
...
def get_db():          # duplikat — nikt go nie używał
    ...
```
Nowy:
```python
from config import settings
engine = create_engine(settings.database_url, echo=False)
```

### `api/dependencies.py`
Stary: `model_path = os.getenv("MODEL_PATH", "./models/herbert-sentiment-v1")`
Nowy: `SentimentPredictor(model_path=settings.model_path)`

### `ml/inference.py`
Stary: własne liczenie ścieżki przez `os.path` i wersja modelu wpisana na sztywno `"herbert-v1.0"`.
Nowy: `model_path: Path = settings.model_path`, `self.version = settings.model_version`.

### `api/services/sentiment_service.py`
Stary: `getattr(predictor, "version", "herbert-v1.0")` — trzecie miejsce z wpisaną wersją.
Nowy: `predictor.version`.

### `ml/train.py`
Stary: `OUTPUT_DIR = "./models/herbert-sentiment-v1"`, `output_dir="./models/checkpoints"`
Nowy: `OUTPUT_DIR = settings.model_path`, `CHECKPOINTS_DIR = PROJECT_ROOT / "models" / "checkpoints"`
— trening zapisuje zawsze w to samo miejsce, z którego API czyta model.

### `ingestion/replay.py` i `ingestion/scheduler.py`
Stary: funkcja `load_config()` czytająca `config.yaml` przy każdym cyklu.
Nowy: `settings.api_url + "/sentiment/analyze-review"`, `settings.ingestion_batch_size`,
`settings.api_timeout_seconds`, `settings.ingestion_interval_seconds`.
Plik `ingestion/config.yaml` usunięty.

### Dashboard — nowy `dashboard/database.py`
Stary (powtórzone w 4 plikach, za każdym razem nowe połączenie i inny adres):
```python
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "...")
engine = create_engine(DB_URL)
```
Nowy (jeden plik, jedna pula połączeń dla całego dashboardu):
```python
@st.cache_resource
def get_engine() -> Engine:
    return create_engine(settings.database_url, pool_pre_ping=True)
```
Strony: `engine = get_engine()`.

### `.env` i `.env.example`
Usunięty nieużywany `BATCH_SIZE`, dodane `MODEL_VERSION`, `API_TIMEOUT_SECONDS`, `INGESTION_BATCH_SIZE`;
interwał ustawiony na 5 s (wartość, która faktycznie działała); `localhost` → `127.0.0.1`.

## Dlaczego tak
- **Jedno źródło prawdy** — zmiana ustawienia w jednym miejscu działa w całym systemie; nie ma sprzecznych wartości.
- **`pydantic-settings`** — standard w projektach FastAPI. Sprawdza typy: np. `INGESTION_INTERVAL_SECONDS=abc`
  zatrzyma program od razu z czytelnym błędem, zamiast wywrócić się później w środku działania.
- **Ścieżki od folderu projektu** — program działa poprawnie niezależnie od tego, skąd zostanie uruchomiony.
- **`127.0.0.1` zamiast `localhost`** — na Windowsie `localhost` bywa najpierw tłumaczony na IPv6 (`::1`),
  co potrafi spowalniać połączenia.
- **Wspólny engine w dashboardzie** — wcześniej każda strona przy każdym odświeżeniu tworzyła nową pulę połączeń.

## Zmiana w uruchamianiu
Dashboard uruchamiamy teraz tak:
```powershell
python -m streamlit run dashboard/app.py
```
`python -m` dodaje bieżący folder (`projekt/`) do ścieżki importów, dzięki czemu dashboard widzi `config.py`.
Samo `streamlit run ...` może zgłosić `ModuleNotFoundError: No module named 'dashboard'`.

## Drobiazgi przy okazji
- `dashboard/pages/2_products.py`: usunięty nieużywany import `plotly.express`.

## Jak sprawdzono
- `settings` wczytuje wartości z `.env`; ścieżka modelu poprawna także przy uruchomieniu z innego folderu (`ml/`).
- Wszystkie 4 strony dashboardu (Streamlit `AppTest`): brak wyjątków, połączenie z bazą, metryki i tabele się renderują.
- API: `POST /sentiment/predict` → `Negative (0.9467)`, `model_version: herbert-v1.0`.
- Symulator: jeden cykl wysłał opinię, `raw_reviews` 46 → 47.
