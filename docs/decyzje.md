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

### Kolejka przetwarzania w bazie (kolumna statusu) zamiast brokera wiadomości (2026-12-11)
- **Dlaczego:** przyjęcie opinii i jej analiza to dwa niezależne kroki — API odpowiada w milisekundach (`202 Accepted`),
  awaria modelu nie gubi opinii (zostaje w bazie ze statusem `failed`), model w pamięci tylko w procesie workera.
  Tabela `raw_reviews` z kolumną `status` sama jest kolejką — bez dodatkowej infrastruktury.
- **Statusy:** `pending` → `processing` → `done` / `failed` (z opisem błędu).
- **Ponawianie:** brak automatycznych powtórek dla błędów modelu — przy tym systemie są trwałe (złe dane / zły model),
  powtórka nic nie da. Błędy przejściowe (baza chwilowo niedostępna) nie zmieniają statusu, więc opinia zostaje `pending`
  i worker weźmie ją ponownie. Wniosek autora: „przy złym modelu ponawianie nie ma sensu”.
- **Koszt:** wynik nie jest dostępny od razu w odpowiedzi; kto potrzebuje natychmiastowego wyniku — `POST /sentiment/predict`.
- **Odrzucone:** przetwarzanie w jednym zapytaniu (klient czeka na model, błąd modelu = utracona opinia);
  RabbitMQ / Redis (poprawne w dużej skali, ale kolejny kontener do utrzymania przy kilku opiniach na sekundę).

### Testy: dubler modelu + osobna baza PostgreSQL (2026-12-14)
- **Dlaczego dubler modelu:** model nie jest w repozytorium (500 MB) i wczytuje się sekundy — testy w CI by nie ruszyły.
  Testy sprawdzają kod systemu (API, kolejka, statusy); jakość modelu — metryki ewaluacyjne.
- **Dlaczego prawdziwy PostgreSQL, a nie SQLite w pamięci:** kolejka używa `FOR UPDATE SKIP LOCKED` i migracji Alembic
  pisanych pod PostgreSQL; SQLite tego nie obsługuje, więc testy sprawdzałyby inną bazę niż produkcyjna.
- **Osobna baza `sentiment_test` z bezpiecznikiem nazwy:** testy czyszczą tabele — nigdy na danych deweloperskich.
- **Odrzucone:** testy na bazie deweloperskiej (utrata danych); mockowanie sesji SQLAlchemy (testy sprawdzałyby mocki, nie SQL).

### Cały system w Docker Compose, jeden obraz dla wszystkich usług (2026-12-20)
- **Dlaczego:** uruchomienie jedną komendą, bez instalowania Pythona i bibliotek; te same wersje na każdym komputerze.
  API, worker, symulator i dashboard mają wspólny kod i biblioteki, więc różnią się tylko komendą startową.
- **Migracje i dane testowe w jednorazowej usłudze `seed`:** pozostałe usługi startują dopiero po jej udanym zakończeniu,
  więc żadna nie trafi na bazę bez tabel.
- **Model jako wolumen tylko do odczytu, nie w obrazie:** mniejszy obraz, podmiana modelu bez budowania.
- **Koszt:** obraz zajmuje ok. 2,5 GB (głównie torch), także w usługach, które modelu nie używają; folder `models/` trzeba dostarczyć osobno.
- **Odrzucone:** osobny obraz dla każdej usługi (mniejsze obrazy, ale kilka plików Dockerfile i list bibliotek do utrzymania);
  Kubernetes (przeznaczony dla wielu serwerów, tu wystarcza jeden).

### Wzorzec Adapter dla źródeł danych (2026-12-21)
- **Dlaczego:** każdy sklep ma własne nazwy pól. Adapter zamienia je na wspólny `ReviewCreate`, więc nowe źródło to nowy plik
  i wpis w `sources/registry.py`, bez zmian w endpoincie, serwisie i workerze.
- **Osobny pakiet `sources/`:** adaptery mają służyć webhookowi i importowi CSV, więc nie należą do samego API.
- **Odrzucone:** `if/elif` w endpoincie (zmiana działającego kodu przy każdym sklepie);
  wymaganie od sklepów naszego formatu (integracja po ich stronie, której nie kontrolujemy).

### Import CSV: częściowy, z raportem błędów (2026-12-23)
- **Dlaczego:** poprawne wiersze trafiają do kolejki, a błędne wracają z numerem wiersza (jak w Excelu) i powodem.
  Przy dużym pliku z kilkoma literówkami sprzedawca nie traci całego importu i wie, co poprawić.
- **Wymagane UTF-8 zamiast zgadywania kodowania:** zgadywanie bywa zawodne; Excel ma opcję „CSV UTF-8”. Separator `,` lub `;` rozpoznawany automatycznie.
- **Odrzucone:** „wszystko albo nic” (jedna literówka blokuje cały plik).

### Ochrona przed duplikatami: numer opinii ze sklepu, duplikat = 200 (2026-12-25)
- **Dlaczego:** sklep ponawia wysyłkę, gdy nie dostał odpowiedzi; sprzedawca może wgrać ten sam CSV dwa razy.
  Opinia jest rozpoznawana po parze (źródło, numer nadany przez sklep), z `UniqueConstraint` w bazie jako ostatnią linią obrony.
- **Duplikat → 200 z numerem istniejącej opinii (idempotencja):** sklep dostaje potwierdzenie, że opinia jest bezpieczna,
  i nie musi obsługiwać specjalnego błędu. W imporcie CSV powtórzone wiersze w osobnej liście `duplicates`.
- **Odrzucone:** porównywanie treści (wolne, a dwie różne opinie mogą mieć tę samą treść);
  `409 Conflict` (poprawne, ale zmusza sklep do traktowania udanej ponownej wysyłki jak błędu).
- **Znane ograniczenie:** dwie identyczne prośby w tej samej chwili → druga dostaje 500 (dane pozostają poprawne).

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

(brak)
