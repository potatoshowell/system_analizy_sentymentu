# Przypięte wersje bibliotek (`requirements.txt`)

## Problem
Wersje były określone jako minimalne (`>=`), np. `transformers>=4.38.0`. Przy instalacji na nowym komputerze
`pip` pobierał **najnowsze** wersje, czyli każda instalacja mogła dać inny zestaw bibliotek.
Konkretny przykład z tego projektu: model był zapisany w `transformers` 5.x, a wymaganie dopuszczało 4.38 —
a różnica między 4.x i 5.x to m.in. usunięcie obsługi TensorFlow.

## Stary kod (fragment)
```text
python-dotenv>=1.0.0
sqlalchemy>=2.0.0
torch>=2.0.0
transformers>=4.38.0
pyyaml>=6.0.0
...
```

## Nowy kod (fragment)
```text
pydantic-settings==2.15.0
SQLAlchemy==2.0.58
torch==2.14.1
transformers==5.20.2
...
```
Wersje = dokładnie te, które są zainstalowane w `.venv` i z którymi system został przetestowany.

## Co jeszcze się zmieniło
- **Dodane:** `pydantic-settings` (nowa konfiguracja, zob. `05_2026-12-07_jedna-konfiguracja.md`).
- **Usunięte:** `python-dotenv` (kod już go nie importuje; `pydantic-settings` instaluje go sam jako swoją zależność)
  oraz `pyyaml` (usunięty `config.yaml`).

## Dlaczego tak
- **Powtarzalność** — `pip install -r requirements.txt` daje identyczne środowisko na każdym komputerze,
  w Dockerze (tydzień 3) i w CI. To samo, co rozwiązało Twój problem przy przeprowadzce, tylko zapobiegawczo.
- **Kontrolowane aktualizacje** — biblioteka zmienia się tylko wtedy, gdy świadomie zmienisz numer, przetestujesz i zrobisz commit.

## Jak sprawdzono
- `pip install --dry-run -r requirements.txt` — nic do zainstalowania (wszystkie wersje zgodne z `.venv`).
- `pip check` — brak konfliktów między bibliotekami.
