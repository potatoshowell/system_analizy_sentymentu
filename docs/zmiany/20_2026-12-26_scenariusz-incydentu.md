# 20. Scenariusz incydentu w symulatorze („wadliwa partia”)

## Problem

Dane demonstracyjne to 200 opinii z Allegro przypisanych losowo do 8 produktów, więc w strumieniu nigdy nic
„się nie dzieje”. Żeby pokazać główną funkcję systemu (samodzielne wykrywanie problemów z jakością,
silnik alertów w tygodniu 5–6), potrzebny jest powtarzalny problem: nagła seria negatywnych opinii o jednym produkcie.

## Stary kod

Brak, to nowa funkcja. Bez zmian zostały `ingestion/replay.py` i `ingestion/scheduler.py`.

## Nowy kod

`ingestion/incident.py`:
- `INCIDENT_TEXTS` — 10 ręcznie napisanych skarg o wspólnym motywie (przestaje działać, grzeje się, nie ładuje).
- `inject_incident(db, product_id, count)`:
  ```python
  if db.get(Product, product_id) is None:
      raise ValueError(f"Produkt o id={product_id} nie istnieje.")

  reviews = [
      StagingReview(
          text=random.choice(INCIDENT_TEXTS),
          rating=random.choice([1, 2]),
          product_id=product_id,
          is_processed=False,
      )
      for _ in range(count)
  ]
  db.add_all(reviews)
  db.commit()
  return len(reviews)
  ```
- Uruchamianie z wiersza poleceń (`argparse`): `--product` (wymagane), `--count` (domyślnie 30, musi być > 0).
  Nieistniejący produkt → komunikat `Błąd: ...` i kod wyjścia 1, bez śladu stosu.

`tests/test_incident.py` — 2 testy: dodanie 30 opinii (produkt, oceny 1–2, treści z listy, `is_processed=False`)
oraz nieistniejący produkt (`ValueError`, w buforze 0 opinii).

## Dlaczego tak

- **Przez `staging_reviews`, a nie wprost do API:** incydent to tylko dane. Opinie idą tą samą drogą co pozostałe
  (symulator → API → kolejka → worker → dashboard), więc demo sprawdza cały system, a istniejący kod symulatora
  się nie zmienia (zasada otwarte–zamknięte, jak przy adapterach).
- **Funkcja oddzielona od `argparse`:** `inject_incident` przyjmuje sesję jako parametr, więc test podaje sesję
  bazy testowej. Część `if __name__ == "__main__"` tylko czyta argumenty i otwiera sesję.
- **Sprawdzenie produktu przed zapisem:** bez niego zapis skończyłby się błędem klucza obcego z bazy
  (nieczytelny komunikat). To samo podejście co `ProductNotFoundError` w API.
- **Wspólny motyw skarg:** wadliwa partia daje powtarzające się objawy; przyda się też przy aspektach (jakość).
- **`random.choice` przy treści i ocenie:** opinie nie są identyczne, a ocena 1–2 odpowiada klasie Negative
  przy trenowaniu modelu.

### Ograniczenia

- Treści są syntetyczne i jednoznacznie negatywne — modelowi łatwo je rozpoznać (opisać w pracy).
- Symulator wysyła opinie w kolejności `id`, więc incydent pojawi się po opiniach, które już czekają w buforze.

## Jak sprawdzić

```powershell
docker compose up -d db
python -m pytest tests/test_incident.py -v       # 2 passed
python -m ingestion.incident --product 999       # Błąd: Produkt o id=999 nie istnieje.
python -m ingestion.incident --product 1 --count 30
```
Potem, przy działającym API, workerze i symulatorze: opinie znikają z bufora co 5 s, a na dashboardzie
(strona Products) udział negatywnych opinii produktu 1 wyraźnie rośnie.

## Własnymi słowami (autor)

