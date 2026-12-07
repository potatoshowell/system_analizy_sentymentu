import random
from datasets import load_dataset
from sqlalchemy import text
from db.session import SessionLocal, engine
from db.models import Product, StagingReview

PRODUCTS_DATA = [
    {"name": "Słuchawki Bezprzewodowe Sony WH-1000XM5", "category": "Elektronika"},
    {"name": "Smartphone Samsung Galaxy S23", "category": "Elektronika"},
    {"name": "Laptop Lenovo Legion 5 Pro", "category": "Komputery"},
    {"name": "Ekspres do kawy DeLonghi Magnifica", "category": "AGD"},
    {"name": "Odkurzacz pionowy Dyson V15", "category": "AGD"},
    {"name": "Klawiatura Mechaniczna Keychron K2", "category": "Komputery"},
    {"name": "Smartwatch Garmin Fenix 7", "category": "Elektronika"},
    {"name": "Myszka Logitech MX Master 3S", "category": "Komputery"},
]

def clear_database():
    print("Czyszczenie bazy danych...")
    with engine.connect() as conn:
        conn.execute(text(
            "TRUNCATE TABLE sentiment_predictions, raw_reviews, staging_reviews, products "
            "RESTART IDENTITY CASCADE"
        ))
        conn.commit()
    print("Baza danych wyczyszczona.")

def seed_database(limit_reviews: int = 200, force: bool = False):
    if force:
        clear_database()

    db = SessionLocal()
    try:
        print("Sprawdzanie, czy baza zawiera juz dane...")
        if db.query(Product).count() > 0:
            print("Baza danych zawiera juz produkty. Pomijanie seedowania.")
            return

        print("Dodawanie slownika produktow...")
        products = [Product(name=p["name"], category=p["category"]) for p in PRODUCTS_DATA]
        db.add_all(products)
        db.commit()

        # Pobieramy stworzone produkty z bazy, aby znać ich ID
        db_products = db.query(Product).all()
        
        print(f"Pobieranie {limit_reviews} recenzji ze zbioru Allegro Reviews...")
        dataset = load_dataset("allegro/klej-allegro-reviews", split="test", streaming=True)
        
        staging_entries = []
        count = 0
        for item in dataset:
            if count >= limit_reviews:
                break
            
            text = item.get("text", "").strip()
            rating = item.get("rating", 3)
            
            # Przypisujemy recenzję do losowego produktu z naszej bazy
            assigned_product = random.choice(db_products)
            
            if text:
                staging_entries.append(
                    StagingReview(
                        text=text,
                        rating=rating,
                        product_id=assigned_product.id,
                        is_processed=False
                    )
                )
                count += 1

        print(f"Zapisywanie {len(staging_entries)} recenzji do tabeli staging_reviews...")
        db.add_all(staging_entries)
        db.commit()
        print("Seedowanie bazy danych zakonczone sukcesem!")

    except Exception as e:
        db.rollback()
        print(f"Blad podczas seedowania: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_database(limit_reviews=200, force=True)