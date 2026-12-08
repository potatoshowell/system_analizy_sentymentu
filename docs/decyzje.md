# Dziennik decyzji

Krótko: co wybrano, dlaczego i co odrzucono. Materiał do rozdziału o architekturze.
Uzasadnienia przy decyzjach z okresu przed 2026-12-07 zostały spisane z perspektywy czasu — sprawdź, czy zgadzają się z Twoimi faktycznymi powodami.

---

## Przyjęte

### FastAPI jako warstwa API
- **Dlaczego:** automatyczna dokumentacja OpenAPI (`/docs`), walidacja danych przez Pydantic, ten sam język (Python) co model ML.
- **Odrzucone:** Flask (brak wbudowanej walidacji i dokumentacji), Django (zbyt ciężki do samego API).

### HerBERT (`allegro/herbert-base-cased`) dotrenowany na Allegro Reviews
- **Dlaczego:** model przygotowany specjalnie dla języka polskiego; zbiór danych to prawdziwe polskie opinie o produktach z ocenami.
- **Mapowanie na 3 klasy:** oceny 1–2 → Negative, 3 → Neutral, 4–5 → Positive.
- **Odrzucone:** zewnętrzne API modeli językowych (koszt każdego zapytania, dane klientów wychodzą poza serwer — RODO).

### PyTorch jako framework ML (2026-12-07)
- **Dlaczego:** domyślny backend Hugging Face Transformers; od wersji 5 biblioteka nie obsługuje już TensorFlow.
- **Odrzucone:** równoległa wersja w TensorFlow/Keras — usunięta jako martwy kod (zob. `docs/zmiany/02_2026-12-07_usuniecie-kodu-tensorflow.md`).

### Konfiguracja przez `pydantic-settings` w jednym pliku `config.py` (2026-12-07)
- **Dlaczego:** jedno źródło prawdy zamiast ustawień w 9 plikach; walidacja typów przy starcie;
  zmienne środowiskowe mają pierwszeństwo przed `.env` (zgodne z zasadą „konfiguracja w środowisku” z metodyki Twelve-Factor App, ułatwia Dockera).
- **Odrzucone:** osobny plik YAML dla symulatora (drugie źródło ustawień, które rozjechało się z `.env`);
  ręczne `os.getenv` w każdym module (brak walidacji, rozjeżdżające się wartości domyślne).

### Przypięte wersje bibliotek (2026-12-07)
- **Dlaczego:** powtarzalna instalacja na każdym komputerze, w Dockerze i w CI.

### Migracje schematu przez Alembic (2026-12-08)
- **Dlaczego:** `create_all` tworzy tylko brakujące tabele i nie zmienia istniejących — dodanie kolumny wymagałoby usunięcia bazy z danymi.
  Migracje to wersjonowana historia schematu (w Gicie), odtwarzalna na każdym środowisku jedną komendą `alembic upgrade head`.
- **Zasada:** schemat zmieniają wyłącznie migracje; `create_all` usunięty z API i z `init_db`.
- **Odrzucone:** `create_all` obok Alembica (dwa źródła prawdy — tabela utworzona „po cichu” nie trafia do migracji);
  ręczne skrypty SQL (brak zapisu, które zmiany wykonano na danej bazie).

### PostgreSQL w Dockerze
- **Dlaczego:** relacyjna baza produkcyjnej klasy, łatwe zapytania analityczne (SQL) dla dashboardu; Docker daje identyczne środowisko na każdym komputerze.
- Port 5433 zamiast domyślnego 5432, żeby nie kolidować z lokalnie zainstalowanym PostgreSQL.

### Streamlit jako dashboard
- **Dlaczego:** szybkie budowanie paneli analitycznych w Pythonie, bez osobnego frontendu.
- **Odrzucone:** React + osobny frontend (zbyt duży nakład pracy względem wartości dla pracy inżynierskiej).

### Symulacja strumienia zamiast prawdziwego sklepu
- **Dlaczego:** brak dostępu do żywego sklepu, scrapowanie stron jest prawnie ryzykowne. Tabela `staging_reviews` działa jak bufor, z którego symulator „odtwarza” opinie.
- **Znane ograniczenie:** recenzje są przypisywane do produktów losowo, więc treść opinii nie zawsze pasuje do produktu. Opisać w pracy jako ograniczenie symulacji.

---

## Planowane (do potwierdzenia przy realizacji)

### Kolejka przetwarzania w bazie (kolumna statusu) zamiast brokera wiadomości
- **Dlaczego:** sklep nie czeka na model, awaria modelu nie gubi danych; nie trzeba dodatkowej infrastruktury.
- **Odrzucone:** RabbitMQ / Redis — poprawne w dużej skali, ale nadmiarowe przy tym wolumenie danych.

### Wzorzec Adapter dla źródeł danych
- **Dlaczego:** webhook, import CSV i symulator trafiają do systemu przez jeden wspólny interfejs; dodanie nowego źródła nie wymaga zmian w reszcie systemu.
