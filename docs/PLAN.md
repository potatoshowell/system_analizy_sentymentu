# Plan pracy (13 tygodni, ~3–4 h dziennie)

Budżet: ~300 h = ~170 h kod + ~100 h pisanie + ~30 h zapasu.

Zasady:
1. Pisanie pracy równolegle od tygodnia 4 (~1 h dziennie).
2. Pokazuj postęp promotorowi co 2–3 tygodnie.
3. **Koniec tygodnia 9 = zamrożenie funkcji.** Potem tylko poprawki błędów.

---

## Tydzień 1 (7–13 XII) — Git i porządki
- [x] Repozytorium Git + prywatne repo na GitHubie, `.gitignore` (bez `.env`, `.venv/`, `models/`, checkpointów)
- [x] Usunąć martwy kod TensorFlow (`ml/tf_train.py`, `ml/inference_tf.py`)
- [x] Usunąć / przenieść `ml/models/checkpoints/` (1,4 GB, niepotrzebne do działania)
- [x] Jedna konfiguracja (dziś rozrzucona: `.env`, `config.yaml`, wartości domyślne w kodzie)
- [x] Usunąć duplikat `get_db` (`db/session.py` vs `api/dependencies.py`)
- [x] Ujednolicić domyślny `DATABASE_URL` (w `dashboard/app.py` błędne dane logowania)
- [x] Przypiąć wersje bibliotek w `requirements.txt` (model zapisany w transformers 5.x)
- [x] Seed: nie czyścić bazy domyślnie (`force=True` w `__main__`), obsłużyć brak tabel

## Tydzień 2 (14–20 XII) — Schemat i kolejka przetwarzania
- [x] Alembic (migracje zamiast `create_all` przy starcie API)
- [x] Zapisywać `original_rating`, `source`, `model_version` (dziś giną)
- [x] Kolejka przetwarzania: opinia zapisywana od razu ze statusem `pending`, osobny worker ją analizuje
- [x] Model ładowany przy starcie API (lifespan) — usuwa problem duplikatów przy pierwszym zapytaniu
- [x] Symulator nie może utknąć na rekordzie, który zwraca błąd (dziś ponawia w nieskończoność)
- [x] `/health` sprawdzający bazę i model

## Tydzień 3 (21–27 XII, święta) — Wdrożenie i testy
- [x] Docker Compose dla całości (API, worker, scheduler, dashboard, baza) — start jednym `docker compose up`
- [x] Szkielet testów pytest (jednostkowe + integracyjne API) — 15 testów, osobna baza `sentiment_test`
- [x] CI w GitHub Actions (testy przy każdym pushu)
- [x] Linter (ruff) w CI

## Tydzień 4 (28 XII – 3 I) — Źródła danych
- [x] Wspólny interfejs źródła danych (wzorzec Adapter)
- [x] Webhook — sklep wysyła opinię na endpoint
- [x] Import pliku CSV
- [x] Ochrona przed duplikatami (webhook i CSV): identyfikator opinii nadany przez sklep
- [ ] Symulator ze **scenariuszem incydentu** („wadliwa partia” produktu X)
- [ ] Zacząć pisanie: najpierw krok 0 i podrozdział 4.1 (szczegóły: [pisanie_pracy.md](pisanie_pracy.md))

## Tydzień 5–6 (4–17 I) — Alerty
- [ ] Tabela `alerts` (produkt, typ, wartość, próg, czas, status)
- [ ] Silnik alertów: udział negatywnych w oknie vs poziom bazowy, minimalna liczba opinii
- [ ] Powiadomienia: e-mail lub webhook (Discord/Slack/Teams)
- [ ] Strona „Alerty” w dashboardzie + baner na stronie głównej

## Tydzień 7 (18–24 I) — Użytkownicy i zarządzanie
- [ ] Logowanie i role (administrator / analityk)
- [ ] CRUD produktów przez API i dashboard
- [ ] Konfiguracja progów alertów z poziomu panelu

## Tydzień 8 (25–31 I) — Dashboard
- [ ] Filtry (daty, kategoria, produkt), automatyczne odświeżanie
- [ ] Strona produktu z trendem
- [ ] Rozbieżności: gwiazdki vs werdykt modelu
- [ ] Aspekty ze słownika (dostawa, jakość, cena, obsługa, zgodność z opisem)
- [ ] Poprawić kolory na stronie MLOps (etykiety `Positive` vs mapa `positive`)

## Tydzień 9 (1–7 II) — Testy i zamrożenie
- [ ] Uzupełnić testy, test wydajności (ile opinii/s)
- [ ] Metryki modelu do podrozdziału ML (macierz pomyłek, F1 per klasa)
- [ ] **Zamrożenie funkcji**

## Tydzień 10–12 (8–28 II) — Pisanie
- [ ] Wymagania, przypadki użycia
- [ ] Architektura, ERD, implementacja
- [ ] Testy, wdrożenie, podsumowanie
- [ ] Pełny tekst u promotora

## Tydzień 13 (1–7 III) — Zapas
- [ ] Poprawki po uwagach promotora
- [ ] Próba demo na obronę (scenariusz incydentu → alert → powiadomienie)

---

## Opcjonalnie (jeśli zostanie czas)
- Automatyczny raport tygodniowy (PDF / e-mail)

## Tylko do rozdziału „Kierunki rozwoju” (nie robić)
- Podsumowanie skarg przez model językowy
- Poprawianie etykiet przez człowieka + ponowny trening
- Obsługa wielu sklepów (multi-tenancy)
