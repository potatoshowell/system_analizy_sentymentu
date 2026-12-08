# Seed: bez kasowania danych domyślnie i działający na pustej bazie

Plik: `db/seed/seed_data.py`

## Problem
1. **Każde uruchomienie kasowało całą bazę.** W bloku `__main__` było na sztywno `force=True`, więc
   `python -m db.seed.seed_data` zawsze wykonywał `TRUNCATE` na wszystkich tabelach — razem z przeanalizowanymi
   opiniami i predykcjami. Jedno przypadkowe uruchomienie = utrata wyników.
2. **Na świeżej bazie skrypt się wywracał.** `TRUNCATE` na tabelach, które jeszcze nie istnieją, kończy się błędem
   `relation "..." does not exist`. Trzeba było pamiętać, żeby najpierw uruchomić `db.init_db`.
3. (drobiazg) Zmienna lokalna `text` miała tę samą nazwę co importowana funkcja `text` z SQLAlchemy — mylące.

## Stary kod

Linie 85–86:
```python
if __name__ == "__main__":
    seed_database(limit_reviews=200, force=True)
```

Linie 28–30 — brak tworzenia tabel przed czyszczeniem:
```python
def seed_database(limit_reviews: int = 200, force: bool = False):
    if force:
        clear_database()
```

Linia 56 — przesłonięcie nazwy `text`:
```python
            text = item.get("text", "").strip()
            ...
            if text:
                ...
                        text=text,
```

## Nowy kod

Tabele tworzone zawsze na początku (operacja bezpieczna — istniejących tabel nie rusza):
```python
from db.init_db import init_db

def seed_database(limit_reviews: int = 200, force: bool = False):
    init_db()

    if force:
        clear_database()
```

Czyszczenie tylko na wyraźne życzenie, przez parametr wiersza poleceń:
```python
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Wypełnia bazę produktami i opiniami testowymi.")
    parser.add_argument("--force", action="store_true", help="najpierw USUWA wszystkie dane z bazy")
    parser.add_argument("--limit", type=int, default=200, help="liczba opinii do pobrania (domyślnie 200)")
    args = parser.parse_args()

    seed_database(limit_reviews=args.limit, force=args.force)
```

Zmiana nazwy zmiennej:
```python
            review_text = item.get("text", "").strip()
            ...
            if review_text:
                ...
                        text=review_text,
```

## Dlaczego tak
- **Operacje niszczące powinny wymagać świadomej decyzji.** To standardowa zasada w narzędziach wiersza poleceń
  (np. `git push --force`, `rm -r`). Teraz domyślne uruchomienie jest bezpieczne: jeśli w bazie są już produkty,
  skrypt nic nie robi.
- **`argparse`** to standardowa biblioteka Pythona do parametrów wiersza poleceń — dostajemy za darmo `--help`
  i możliwość zmiany liczby opinii bez edycji kodu.
- **`init_db()` na początku** usuwa zależność od kolejności kroków. `create_all` tworzy tylko brakujące tabele,
  więc wywołanie go wielokrotnie niczego nie psuje (operacja idempotentna).
  W tygodniu 2 tworzenie tabel przejmą migracje Alembic — wtedy to wywołanie zostanie zamienione.

## Jak teraz używać
```powershell
python -m db.seed.seed_data                    # pierwsze wypełnienie; jeśli dane są — nic nie robi
python -m db.seed.seed_data --force            # reset demo: USUWA wszystko i wgrywa 200 opinii od nowa
python -m db.seed.seed_data --force --limit 500
python -m db.seed.seed_data --help
```
Osobne `python -m db.init_db` nie jest już potrzebne przed seedem.

## Jak sprawdzono
- `--help` wyświetla opis parametrów.
- Główna baza bez `--force`: przed i po — `products=8 staging=200 raw=46` (dane nienaruszone).
- Nowa, pusta baza testowa z `--force --limit 5`: tabele utworzone, `products=8 staging=5`; baza testowa usunięta.
