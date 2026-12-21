# 17. Wzorzec Adapter i webhook dla sklepów

## Problem

System przyjmował opinie tylko w jednym formacie (`POST /reviews`). Prawdziwe sklepy nazywają pola po swojemu, np. `gwiazdki` zamiast `original_rating`. Dopisywanie `if/elif` w endpoincie dla każdego sklepu oznaczałoby zmianę działającego kodu przy każdym nowym źródle.

## Stary kod

`api/routers/reviews.py:11-18`: jedyne wejście dla opinii, przyjmuje wyłącznie format `ReviewCreate`. Ten kod się nie zmienił.

## Nowy kod

**`sources/base.py`**: wspólny interfejs, który musi spełnić każdy adapter.
```python
class ReviewSource(ABC):
    name: str

    @abstractmethod
    def to_review(self, raw: dict) -> ReviewCreate:
        ...
```

**`sources/shop_a.py`, `sources/shop_b.py`**: po jednym adapterze na sklep. Sklep B:
```python
return ReviewCreate(
    product_id=raw.get("produkt"),
    review_text=raw.get("komentarz"),
    original_rating=raw.get("gwiazdki"),
    source=self.name,
)
```

**`sources/registry.py`**: słownik `SOURCES` (nazwa → adapter) i funkcja `get_source(name)`, która dla nieznanej nazwy zwraca `None`.

**`api/routers/webhooks.py`**: `POST /webhooks/{source_name}`, podłączony w `api/main.py`. Kolejne kroki:
1. znajdź adapter po nazwie z adresu,
2. przetłumacz dane na `ReviewCreate`,
3. zapisz przez istniejące `SentimentService.create_review`.

| Sytuacja | Kod |
|---|---|
| opinia przyjęta do kolejki | 202 |
| nieznany sklep albo nieistniejący produkt | 404 |
| brak treści, ocena spoza 1–5 | 422 |

## Dlaczego tak

- **Adapter**: różnice między sklepami są zamknięte w ich adapterach. Nowy sklep to nowy plik i dwie linijki w `registry.py`. Endpoint, serwis i worker się nie zmieniają (zasada otwarte–zamknięte).
- **Osobny folder `sources/`, a nie `api/`**: z tych samych adapterów ma korzystać import CSV, który nie musi przechodzić przez endpoint.
- **`raw.get("x")` zamiast `raw["x"]`**: brakujące pole daje `None`, a wtedy walidację robi `ReviewCreate`. `raw["x"]` rzuciłoby `KeyError`, czyli błąd 500.
- **Własna obsługa `ValidationError`**: FastAPI sam zwraca 422 tylko dla danych, które sam sprawdza. Tutaj `ReviewCreate` powstaje w naszym kodzie, więc bez `except` błąd sklepu wyglądałby jak awaria serwera (500).

## Znane ograniczenia

- **Brak uwierzytelniania**: opinię wyśle każdy, kto zna adres. Klucz dla sklepu planowany razem z logowaniem.
- **Brak ochrony przed duplikatami**: ta sama opinia wysłana dwa razy zapisze się dwa razy. Widać to po ręcznym teście (opinie 207 i 208).
- W odpowiedzi 422 pola mają nasze nazwy (`review_text`), a nie nazwy sklepu (`komentarz`).

## Jak sprawdzić

W `/docs` → `POST /webhooks/{source_name}`:

| `source_name` | Body | Kod |
|---|---|---|
| `shop_b` | `{"produkt": 3, "komentarz": "Super słuchawki!", "gwiazdki": 5}` | 202 |
| `shop_x` | to samo | 404 |
| `shop_b` | `{"produkt": 3, "gwiazdki": 9}` | 422 |
| `shop_b` | `{"produkt": 999, "komentarz": "Super!", "gwiazdki": 5}` | 404 |

Sprawdzone ręcznie 2026-12-21, wszystkie kody zgodne, a przyjęte opinie worker oznaczył jako `done`. Testy automatyczne: `tests/test_webhooks.py` (3 testy: poprawna opinia, nieznany sklep, zła ocena), cały zestaw: 19 passed.

## Własnymi słowami (autor)

<!-- uzupełnij -->
