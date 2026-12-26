# Kontekst pracy dyplomowej — dla asystenta AI przy pisaniu

> Ten plik dołączaj na początku rozmowy z AI (Word / claude.ai) razem z `decyzje.md`.
> Aktualizuj co 2–3 tygodnie. Ostatnia aktualizacja: 2026-12-25.

## Podstawowe informacje

- **Temat:** „System analizy sentymentu opinii użytkowników z dashboardem analitycznym”
- **Rodzaj:** praca inżynierska (studia I stopnia, 7 semestrów)
- **Kierunek:** Inżynieria Oprogramowania
- **Uczelnia / wydział:** [UZUPEŁNIJ]
- **Promotor:** [UZUPEŁNIJ]
- **Termin oddania:** ok. początek marca 2027
- **Założenie z karty tematu:** klasyfikacja sentymentu z użyciem dostrojonego (fine-tuned) modelu typu BERT.
- **Wskazówka promotora:** nacisk na **inżynierię oprogramowania** (architektura, implementacja, testy, wdrożenie). Model ML jest jednym z komponentów, nie głównym tematem pracy.

## Wymagania redakcyjne

- Objętość: [UZUPEŁNIJ]
- Styl cytowania: [UZUPEŁNIJ, np. IEEE / APA / przypisy]
- Forma: [UZUPEŁNIJ: bezosobowa („zaimplementowano”) czy „autor”]
- Szablon uczelni: [UZUPEŁNIJ]

## O czym jest system (w jednym akapicie)

System automatycznie analizuje polskojęzyczne opinie klientów o produktach w sklepie internetowym.
Opinie napływają strumieniowo, są klasyfikowane przez model językowy HerBERT (polski model typu BERT,
dostrojony na zbiorze Allegro Reviews) jako pozytywne, neutralne lub negatywne, zapisywane w bazie
PostgreSQL i prezentowane w dashboardzie analitycznym. Odbiorcą jest menedżer produktu / analityk,
który zamiast czytać tysiące opinii, widzi trendy, problematyczne produkty i metryki pracy modelu.
System działa na własnym serwerze (dane klientów nie trafiają do zewnętrznych usług — RODO, brak opłat za zapytania).

## Stos technologiczny

| Warstwa | Technologia |
|---|---|
| Model | HerBERT (`allegro/herbert-base-cased`), fine-tuning w PyTorch + Hugging Face Transformers |
| Dane treningowe | `allegro/klej-allegro-reviews` (oceny 1–2 → negatywna, 3 → neutralna, 4–5 → pozytywna) |
| API | FastAPI + Pydantic, serwer Uvicorn |
| Baza danych | PostgreSQL, SQLAlchemy, migracje Alembic |
| Przetwarzanie | kolejka w bazie (kolumna statusu) + osobny proces worker |
| Pozyskiwanie danych | symulator strumienia (APScheduler), webhook, import CSV (wzorzec Adapter) |
| Dashboard | Streamlit + Plotly |
| Jakość i wdrożenie | pytest, ruff, GitHub Actions (CI), Docker + Docker Compose |

## Stan realizacji

**Ważne dla AI: opisuj w tekście tylko to, co jest w kolumnie „Gotowe”.** Funkcje planowane można
opisywać wyłącznie jako projekt / kierunki rozwoju, dopóki nie zostaną zaimplementowane.

| Gotowe | Planowane |
|---|---|
| Fine-tuning modelu HerBERT (3 klasy) | |
| API: predykcja (`/sentiment/predict`) i przyjmowanie opinii do kolejki (`POST /reviews`, 202) | |
| Webhook dla sklepów (`POST /webhooks/{source_name}`), formaty tłumaczone przez wzorzec Adapter | Klucze API dla sklepów |
| Import CSV (`POST /imports/{source_name}`): poprawne wiersze do kolejki, błędne w raporcie z numerem wiersza; obsługa plików z Excela | |
| Ochrona przed duplikatami (webhook i CSV): numer opinii nadany przez sklep; ponowna wysyłka → 200 z istniejącą opinią (idempotencja), w CSV lista `duplicates` | |
| Baza danych: produkty, opinie, predykcje | Silnik alertów + powiadomienia (e-mail / komunikator) |
| Symulator strumienia opinii + scenariusz incydentu („wadliwa partia”: `python -m ingestion.incident --product N --count 30`) | Logowanie i role użytkowników |
| Dashboard: przegląd, produkty, monitoring modelu | Rozbieżności ocena vs treść, aspekty (dostawa, jakość, cena) |
| Jedna konfiguracja (`pydantic-settings`), przypięte wersje bibliotek | |
| Pełna konteneryzacja: cały system (baza, migracje i seed, API, worker, symulator, dashboard) startuje jednym `docker compose up` | |
| CI: GitHub Actions przy każdym pushu uruchamia linter (ruff) i testy (z PostgreSQL) | |
| Testy automatyczne: 29 (jednostkowe + integracyjne API i kolejki), osobna baza testowa | |
| Migracje schematu bazy (Alembic) | |
| Zapis oceny klienta, źródła opinii i wersji modelu | |
| Model wczytywany przy starcie API (lifespan), endpoint `/health` (200/503) | |
| Kolejka przetwarzania w bazie (statusy pending/processing/done/failed) + osobny proces worker | |

## Proponowana struktura pracy (do potwierdzenia z promotorem)

1. **Wstęp** — problem (nadmiar opinii, ręczna analiza niemożliwa), cel i zakres pracy.
2. **Przegląd zagadnienia i istniejących rozwiązań** — analiza sentymentu, modele typu BERT, narzędzia komercyjne (monitoring opinii i marki), nisza projektu.
3. **Analiza wymagań** — wymagania funkcjonalne i niefunkcjonalne, aktorzy, przypadki użycia.
4. **Projekt systemu** — architektura, przepływ danych, baza danych (ERD), API, uzasadnienie wyboru technologii.
5. **Implementacja** — kluczowe komponenty, w tym podrozdział o przygotowaniu i dostrojeniu modelu.
6. **Testy i ewaluacja** — testy jednostkowe i integracyjne, wydajność, metryki modelu.
7. **Wdrożenie i instrukcja użytkowania.**
8. **Podsumowanie** — wnioski, ograniczenia, kierunki rozwoju.

## Słownik pojęć (używać konsekwentnie)

| Używaj | Zamiast | Uwagi |
|---|---|---|
| opinia | recenzja, komentarz | zgodnie z tematem pracy |
| system | aplikacja, program | całość; „komponent/moduł” dla części |
| sentyment: pozytywny / neutralny / negatywny | nastrój, wydźwięk (zamiennie) | |
| model (klasyfikacji sentymentu) | sieć, AI | |
| dostrajanie (fine-tuning) | douczanie, trenowanie od zera | przy pierwszym użyciu podać oba terminy |
| dashboard analityczny | panel, kokpit (zamiennie) | zgodnie z tematem pracy |
| pewność predykcji (confidence) | prawdopodobieństwo | |
| czas wnioskowania (inferencji) | czas działania | |
| użytkownik biznesowy / menedżer produktu | klient | „klient” = autor opinii w sklepie |

## Znane ograniczenia (opisać uczciwie w pracy)

- Opinie ze zbioru Allegro Reviews są przypisywane do produktów losowo — treść nie zawsze pasuje do produktu (ograniczenie symulacji).
- Zbiór danych jest niezbalansowany (przewaga opinii pozytywnych); klasa neutralna jest najtrudniejsza.
- Brak integracji z prawdziwym sklepem — strumień danych jest symulowany; webhook i import CSV sprawdzone na przykładowych formatach sklepów.
- Webhook i import CSV nie wymagają (jeszcze) klucza API.
- Ochrona przed duplikatami działa tylko dla opinii z numerem nadanym przez sklep; dwie identyczne prośby
  w tej samej chwili dają błąd 500 przy drugiej (w bazie i tak zostaje jedna opinia).

## Zasady dla asystenta AI

- Nie wymyślaj źródeł, cytatów, liczb ani wyników — jeśli brakuje danych, wstaw `[DO UZUPEŁNIENIA]`.
- Styl naukowy, język polski, terminologia zgodnie ze słownikiem powyżej.
- Nie opisuj funkcji z kolumny „Planowane” jako gotowych.
- Preferuj korektę, wskazówki i pytania zamiast pisania całych rozdziałów za autora.
