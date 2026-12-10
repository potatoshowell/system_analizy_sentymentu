# 09 — Model wczytywany przy starcie API (lifespan)

Kod wpisany przez autora w trybie nauki.

## Problem

Model (~500 MB) wczytywał się **leniwie** (lazy loading) — przy pierwszym zapytaniu, które go potrzebowało
(`SentimentModelSingleton.get_predictor()` w `api/dependencies.py`). Skutki:
1. **Duplikaty:** pierwsza opinia trwała > 10 s, symulator (timeout `API_TIMEOUT_SECONDS=10`) uznawał to za błąd
   i wysyłał ją ponownie, choć API zdążyło ją zapisać.
2. **Wyścig wątków:** FastAPI obsługuje zapytania równolegle; dwa jednoczesne pierwsze zapytania widziały `_predictor is None`
   i oba wczytywały model.
3. **Późny błąd:** zła ścieżka do modelu wychodziła dopiero przy pierwszej opinii, nie przy starcie.

## Stary kod (`api/dependencies.py`, linie 22–48)
```python
class SentimentModelSingleton:
    _predictor: SentimentPredictor | None = None

    @classmethod
    def get_predictor(cls) -> SentimentPredictor:
        if cls._predictor is None:
            cls._predictor = SentimentPredictor(model_path=settings.model_path)
        return cls._predictor

def get_model() -> SentimentPredictor:
    return SentimentModelSingleton().get_predictor()
```

## Nowy kod

`api/main.py`:
```python
from contextlib import asynccontextmanager

from config import settings
from ml.inference import SentimentPredictor


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"Ładowanie modelu z {settings.model_path}...")
    app.state.predictor = SentimentPredictor(model_path=settings.model_path)
    print("Model załadowany.")
    yield


app = FastAPI(..., lifespan=lifespan)
```

`api/dependencies.py` (klasa singletonu usunięta):
```python
def get_model(request: Request) -> SentimentPredictor:
    return request.app.state.predictor
```

## Dlaczego tak

- **Zachłanne ładowanie (eager loading):** model wczytuje się raz, **zanim** API przyjmie pierwsze zapytanie
  (komunikaty pojawiają się przed `Application startup complete.`). Pierwsza opinia jest tak samo szybka jak kolejne —
  znika przyczyna duplikatów i wyścigu wątków.
- **Fail fast („zawiedź szybko”):** zła ścieżka `MODEL_PATH` → API **nie wystartuje** i od razu pokaże błąd,
  zamiast działać pozornie i wywalić się godzinami później przy pierwszej opinii.
- **`lifespan`:** mechanizm FastAPI na kod startowy (przed `yield`) i końcowy (po `yield`, przy zamykaniu).
  `@asynccontextmanager` zamienia funkcję z `yield` w obiekt „wejście/wyjście”, którego oczekuje FastAPI.
- **`app.state`:** miejsce na obiekty wspólne dla całej aplikacji.
- **`request.app` zamiast importu `app`:** `main.py` importuje routery, routery importują `dependencies.py` —
  import `app` z `main.py` w `dependencies.py` zamknąłby koło (*circular import*, `ImportError: partially initialized module`).
  `request: Request` w parametrach to sygnał dla FastAPI: „wstaw tu aktualne zapytanie”; zapytanie zna swoją aplikację.
- **Wstrzykiwanie zależności (dependency injection):** router dalej ma `Depends(get_model)` i nie wymagał żadnej zmiany —
  zmieniła się jedna funkcja, z której korzystają wszystkie endpointy.
- Pułapka po drodze: VS Code podpowiedział `from projekt.dashboard import app` — to moduł **Streamlit**, nie API.

## Jak sprawdzić
```powershell
uvicorn api.main:app --reload
```
- „Ładowanie modelu…” / „Model załadowany.” przed `Application startup complete.`
- Pierwsze `POST /sentiment/predict` w `/docs` — ułamek sekundy.
- `MODEL_PATH=models/nie-ma` w `.env` → API nie startuje (błąd przy `from_pretrained`). Przywrócić poprawną ścieżkę.

Koszt: przy `--reload` każda zmiana w kodzie to ponowne wczytanie modelu (kilka–kilkanaście sekund). Akceptowalne.

## Własnymi słowami (autor)

_Np.: czym różni się ładowanie leniwe od zachłannego i co dało przeniesienie modelu do lifespan._
