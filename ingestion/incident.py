"""Scenariusz incydentu: seria negatywnych opinii o jednym produkcie („wadliwa partia”).

Użycie: python -m ingestion.incident --product 1 --count 30
Opinie trafiają do staging_reviews, dalej wysyła je zwykły symulator (scheduler).
"""
import argparse
import random

from sqlalchemy.orm import Session

from db.models import Product, StagingReview
from db.session import SessionLocal

INCIDENT_TEXTS = [
    "Po trzech dniach przestał działać, nie da się go włączyć.",
    "Urządzenie bardzo się nagrzewa, po godzinie nie da się go dotknąć.",
    "Nie ładuje się, dioda mruga na czerwono. Odsyłam.",
    "Druga sztuka z tym samym problemem, po tygodniu martwe.",
    "Wyłącza się samo co kilka minut. Wadliwy egzemplarz.",
    "Bateria trzyma może godzinę, a w opisie było kilkanaście.",
    "Po aktualizacji przestał reagować na przyciski. Tragedia.",
    "Obudowa pękła przy pierwszym użyciu, słaba jakość wykonania.",
    "Śmierdzi spalenizną przy ładowaniu, boję się go używać.",
    "Reklamacja po 5 dniach, sprzedawca mówi, że to nie pierwszy taki przypadek.",
]


def inject_incident(db: Session, product_id: int, count: int) -> int:
    """Dodaje do staging_reviews `count` negatywnych opinii o produkcie. Zwraca liczbę dodanych."""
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Symuluje incydent: serię negatywnych opinii o jednym produkcie.")
    parser.add_argument("--product", type=int, required=True, help="id produktu z wadliwą partią")
    parser.add_argument("--count", type=int, default=30, help="liczba negatywnych opinii (domyślnie 30)")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count musi być większe od 0")

    session = SessionLocal()
    try:
        added = inject_incident(session, args.product, args.count)
        print(f"Dodano {added} negatywnych opinii o produkcie {args.product}. Wyśle je symulator (scheduler).")
    except ValueError as e:
        parser.exit(1, f"Błąd: {e}\n")
    finally:
        session.close()
