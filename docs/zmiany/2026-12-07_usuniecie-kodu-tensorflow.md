# Usunięcie martwego kodu TensorFlow

## Problem
W `ml/` leżały dwa pliki z alternatywną wersją treningu i wnioskowania w TensorFlow:
- `ml/tf_train.py` — trening HerBERT w Keras,
- `ml/inference_tf.py` — wnioskowanie w TensorFlow.

VS Code podkreślał na żółto `import tensorflow`, bo pakiet nie jest zainstalowany (nie ma go w `requirements.txt`).
Ale to nie jedyny problem — **tego kodu nie da się uruchomić nawet po instalacji TensorFlow**:

1. Zainstalowana biblioteka `transformers` 5.20.2 **nie zawiera już modeli TensorFlow** (`TFAutoModelForSequenceClassification` nie istnieje — sprawdzone).
2. `tf_train.py` używa błędnej nazwy zbioru danych `allegro/allegro_reviews` (poprawna, używana w `train.py`: `allegro/klej-allegro-reviews`).
3. `inference_tf.py` był niedokończony — funkcja `predict_sentiment` tokenizowała tekst i nic nie zwracała.

Żaden inny plik projektu nie importował tych modułów.

## Stary kod (fragmenty)
`ml/tf_train.py`:
```python
import tensorflow as tf
from transformers import AutoTokenizer, TFAutoModelForSequenceClassification
...
dataset = load_dataset("allegro/allegro_reviews", split=...)
```

`ml/inference_tf.py`:
```python
def predict_sentiment(text: str, tokenizer, model):
    inputs = tokenizer(text, return_tensors='tf', )
    # koniec funkcji — brak predykcji i return
```

## Nowy kod
Pliki usunięte. Jedyna ścieżka ML w projekcie to PyTorch:
- `ml/train.py` — trening,
- `ml/inference.py` — wnioskowanie (używane przez API).

## Dlaczego tak
- Martwy kod myli (Ty sam nie byłeś pewien, czy jest potrzebny) i na obronie może paść pytanie „po co to jest?”.
- Utrzymywanie dwóch frameworków (PyTorch + TensorFlow) do tego samego zadania nic nie daje — model w produkcji i tak działa w PyTorch.
- Pliki zostają w historii Gita (commit `69cdd67`), więc w razie potrzeby można je odzyskać:
  `git show 69cdd67:ml/tf_train.py`

## Do pracy dyplomowej
Jeśli chcesz wspomnieć o wyborze frameworka: „Wybrano PyTorch, ponieważ jest domyślnym backendem biblioteki
Hugging Face Transformers (od wersji 5 jedynym obsługiwanym)”. Pasuje do `docs/decyzje.md`.

## Jak sprawdzić
```powershell
python -m ml.inference    # model nadal działa: "Wynik: Positive (pewność: ...)"
```
