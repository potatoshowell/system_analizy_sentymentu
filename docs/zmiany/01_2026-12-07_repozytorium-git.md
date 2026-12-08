# Repozytorium Git i .gitignore

## Problem
Projekt nie był pod kontrolą wersji. Po przeniesieniu na nowy komputer jedyna kopia pracy dyplomowej leżała na jednym dysku,
a zmiany nie miały historii (nie da się cofnąć ani porównać „przed/po”).

## Stary kod (`.gitignore`)
```gitignore
.env
__pycache__/
*.pyc
.pytest_cache/
.venv/
data/raw/*
data/staging/*
models/*
!models/README.md
!data/README.md
```
Brakowało wykluczenia checkpointów treningu w `ml/models/` (1,4 GB) oraz folderu `.venv_old/` (stare środowisko ze starego komputera).

## Nowy kod (`.gitignore`)
```gitignore
# Sekrety
.env

# Środowiska Pythona
.venv/
.venv_old/
__pycache__/
*.pyc
.pytest_cache/

# Dane
data/raw/*
data/staging/*
!data/README.md

# Modele i checkpointy (za duże do repozytorium)
models/*
!models/README.md
ml/models/
*.safetensors
*.pt
*.pth
*.bin
```

## Dlaczego tak
- **`.env`** zawiera hasło do bazy — sekretów nie trzyma się w repozytorium (do repo trafia tylko `.env.example`).
- **Modele i checkpointy** ważą setki MB / GB; GitHub odrzuca pliki > 100 MB, a repozytorium służy do kodu, nie do danych binarnych.
  Dodatkowe wzorce (`*.safetensors`, `*.pt`, …) chronią przed przypadkowym dodaniem wag modelu z innego folderu.
- **Środowiska** (`.venv`) odtwarza się z `requirements.txt`, nie przenosi się ich (to było źródłem problemu przy przeprowadzce).
- Pierwszy commit to **stan projektu przed poprawkami** — punkt odniesienia, do którego zawsze można wrócić.

## Ważne: model nie jest w repozytorium
Folder `models/herbert-sentiment-v1/` (~500 MB) trzeba zabezpieczyć osobno (np. dysk w chmurze, pendrive).
Ewentualnie można go odtworzyć skryptem `ml/train.py`, ale trening trwa długo.

## Jak sprawdzić
```powershell
git status            # nie powinno być .env, .venv, models/
git log --oneline     # widać pierwszy commit
```
