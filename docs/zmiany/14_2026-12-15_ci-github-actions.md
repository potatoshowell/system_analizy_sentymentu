# 14 — CI: testy w GitHub Actions przy każdym pushu

Plik konfiguracyjny podany przez Claude'a z objaśnieniem, utworzony i wypchnięty przez autora.

## Problem

16 testów (notatka 13) działało tylko wtedy, gdy autor pamiętał, żeby je uruchomić — i tylko na jego komputerze,
gdzie coś może działać „przypadkiem” (np. biblioteka zainstalowana ręcznie, a niewpisana do `requirements.txt` — jak `httpx`).

## Nowy plik `.github/workflows/tests.yml`
```yaml
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_USER: postgres, POSTGRES_PASSWORD: postgrespassword, POSTGRES_DB: sentiment_test }
        ports: ["5432:5432"]
        options: --health-cmd pg_isready ...
    env:
      TEST_DATABASE_URL: postgresql://postgres:postgrespassword@localhost:5432/sentiment_test
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5    # python 3.10, cache: pip
      - run: pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
      - run: pip install -r requirements.txt
      - run: pytest -v
```

## Dlaczego tak

- **CI (ciągła integracja):** każdy push → świeża maszyna → instalacja od zera → testy → ✅/❌ przy commicie.
  Testy uruchamiają się zawsze, w czystym środowisku; historia zielonych commitów dokumentuje jakość.
- **`services: postgres`:** testy integracyjne potrzebują prawdziwego PostgreSQL (decyzja z notatki 13) —
  kontener obok joba, ta sama wersja (16) co w `docker-compose.yml`. `pg_isready` — GitHub czeka, aż baza będzie gotowa.
- **`TEST_DATABASE_URL`:** `tests/conftest.py` czyta tę zmienną; w CI baza jest na porcie 5432 (lokalnie 5433).
  Hasło jawne — baza istnieje kilka minut i znika razem z maszyną.
- **PyTorch w wersji CPU, instalowany osobno:** domyślny `torch` na Linuksie to wersja z CUDA (> 2 GB). Testy nie używają
  modelu, ale importują `torch` (przez `ml/inference.py`). Później `pip install -r requirements.txt` widzi, że
  `torch==2.14.1` już jest.
- **`cache: pip`:** pobrane pakiety zapamiętane między uruchomieniami — kolejne przebiegi szybsze.
- **Bez `.env` i bez modelu:** `config.py` ma wartości domyślne, testy używają `FakePredictor` — w tym miejscu widać,
  po co dubler modelu.

## Jak sprawdzić
GitHub → zakładka **Actions** → workflow „Testy”. Test CI przez autora: celowo zepsuty test (`"Postitive"`) →
commit `a1ee8a7` → ❌; po naprawie → ✅.

## Własnymi słowami (autor)

_Np.: co się dzieje po `git push` i co daje CI w porównaniu z uruchamianiem testów u siebie._
