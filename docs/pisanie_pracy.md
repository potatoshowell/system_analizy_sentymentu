# Jak pisać pracę — plan i materiały

Ściąga z rozmowy z 2026-12-23. Uzupełnia [kontekst_pracy.md](kontekst_pracy.md) (co jest w systemie)
i [decyzje.md](decyzje.md) (dlaczego tak).

## Krok 0: zanim powstanie pierwsze zdanie

- [ ] Zdobyć **szablon uczelni** (strona tytułowa, marginesy, czcionka): strona wydziału albo dziekanat.
- [ ] Ustalić **objętość**, **styl cytowania** i **formę** („zaimplementowano” czy „autor zaimplementował”).
      Wpisać je w pola `[UZUPEŁNIJ]` w `kontekst_pracy.md`.
- [ ] Sprawdzić **zasady uczelni dotyczące AI**: czy wymagane jest oświadczenie o użyciu AI, czy generowanie tekstu jest zabronione.
      Prace sprawdza system antyplagiatowy JSA.
- [ ] Wysłać promotorowi **strukturę pracy** (sekcja „Proponowana struktura pracy” w `kontekst_pracy.md`) z prośbą o akceptację.

## Kolejność pisania

Wstęp pisze się **na końcu**, bo streszcza całą pracę. Zaczynać od rozdziałów, do których jest już materiał.

| Rozdział | Materiał | Stan |
|---|---|---|
| 4. Projekt systemu | `decyzje.md`, diagram architektury w `CLAUDE.md`, `db/models.py` | ✅ prawie gotowy |
| 5. Implementacja | notatki `docs/zmiany/01–18` | ✅ bardzo dużo |
| 7. Wdrożenie | notatka 16 (Docker), sekcje uruchomienia w `CLAUDE.md` | ✅ gotowy |
| 6. Testy i ewaluacja | notatki 13–15, 17, 18 | ⚠️ testy są, **brakuje metryk modelu** (accuracy, F1, macierz pomyłek) |
| 3. Analiza wymagań | do spisania na podstawie tego, co zbudowano | ⚠️ |
| 2. Przegląd rozwiązań | **prawdziwe źródła z literatury** (Google Scholar) | ❌ |
| 1. Wstęp, 8. Podsumowanie | na końcu | — |

**Pierwszy cel:** szkic podrozdziału **4.1 „Architektura systemu”** (1–2 strony): komponenty, rola każdego, przepływ opinii.
Materiał: diagram z `CLAUDE.md`, decyzja o kolejce w `decyzje.md`. Szkic wkleić Claude'owi w VS Code do przeglądu.

## Co podkreślić (każdy punkt = podrozdział)

1. **Kolejka w bazie + worker**: API odpowiada od razu (202), awaria modelu nie gubi opinii. Notatka 11.
2. **Wzorzec Adapter**: nowy sklep to nowy plik, reszta systemu bez zmian. Wzorzec projektowy z uzasadnieniem. Notatki 17–18.
3. **Migracje Alembic**: wersjonowany schemat zamiast „usuń bazę i utwórz od nowa”. Notatki 07–08.
4. **Testy na prawdziwym PostgreSQL + dubler modelu**: i dlaczego nie SQLite. Notatka 13.
5. **CI**: każdy push uruchamia linter i testy. Notatki 14–15.
6. **Docker Compose**: cały system jedną komendą, jednorazowa usługa `seed`. Notatka 16.
7. **Import CSV**: częściowy import z raportem błędów, 400 a 422, pliki z Excela. Notatka 18.

Sekcje „Napotkane błędy” w notatkach (np. stary pip w obrazie Dockera, `localhost` w kontenerze) to dobry materiał
do rozdziału o implementacji, bo pokazują rzeczywistą pracę inżynierską.

## Rysunki i zrzuty ekranu

- [ ] Diagram architektury (z `CLAUDE.md`, narysować w draw.io)
- [ ] Diagram ERD bazy: wygenerować w DBeaver lub pgAdmin z działającej bazy
- [ ] Diagram sekwencji „życie opinii”: symulator → API (202) → kolejka → worker → dashboard
- [ ] Zrzuty: `/docs` (Swagger), dashboard, zielone CI na GitHubie, `docker compose ps`, odpowiedź importu CSV

## Jak używać Claude w Wordzie

1. **Na początku każdej rozmowy dołączyć** `kontekst_pracy.md` i `decyzje.md`; przy konkretnym podrozdziale także właściwą notatkę z `docs/zmiany/`.
2. **Nie prosić o napisanie całego rozdziału.** Najpierw własny szkic (nawet chaotyczny), potem prośba:
   „popraw styl na naukowy, nie zmieniaj treści, zaznacz, gdzie brakuje uzasadnienia”.
   Zalążki akapitów: sekcje **„Własnymi słowami (autor)”** w notatkach.
3. **Każde źródło sprawdzić w Google Scholar.** AI potrafi podać nieistniejący artykuł.

## Rytm pracy

Kod i pisanie równolegle, np. 2 dni kod, 1 dzień pisanie.
