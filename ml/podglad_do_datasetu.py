import pandas as pd
from datasets import load_dataset

def explore():
    print("🚀 Ładowanie małego fragmentu zbioru danych z Hugging Face...")
    try:
        # Zmieniona nazwa na poprawną: allegro/klej-allegro-reviews
        dataset = load_dataset('allegro/klej-allegro-reviews', split='train[:100]')

        print("\n--- 1. INFORMACJE O STRUKTURZE (SCHEMA) ---")
        print("Dostępne kolumny (cechy):", dataset.column_names)
        print("Liczba załadowanych wierszy:", len(dataset))

        # Konwertujemy do Pandas DataFrame
        df = pd.DataFrame(dataset)
        
        print("\n--- 2. PIERWSZE 5 WIERSZY (PODGLĄD DANYCH) ---")
        print(df.head())

        print("\n--- 3. ROZKŁAD OCEN (RATING) ---")
        # Dodane nawiasy przy sort_index()
        print(df['rating'].value_counts().sort_index())

        print("\n--- 4. PRZYKŁADOWE RECENZJE ---")
        for i in range(3):
            print(f"\n--- Próbka #{i+1} ---")
            print(f"Ocena (rating): {df.iloc[i]['rating']}")
            print(f"Tekst recenzji: {df.iloc[i]['text']}")

    except Exception as e:
        print(f"\n❌ Błąd: {e}")

if __name__ == "__main__":
    explore()