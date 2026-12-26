"""Testy scenariusza incydentu: negatywne opinie trafiają do bufora symulatora."""
import pytest

from db.models import StagingReview
from ingestion.incident import INCIDENT_TEXTS, inject_incident


def test_incident_adds_negative_reviews_for_product(db, product):
    added = inject_incident(db, product.id, 30)

    assert added == 30
    saved = db.query(StagingReview).all()
    assert len(saved) == 30
    assert all(r.product_id == product.id for r in saved)
    assert all(r.rating in (1, 2) for r in saved)
    assert all(r.text in INCIDENT_TEXTS for r in saved)
    assert all(r.is_processed is False for r in saved)  # czekają na symulator


def test_incident_for_unknown_product_adds_nothing(db):
    with pytest.raises(ValueError, match="nie istnieje"):
        inject_incident(db, 999, 10)

    assert db.query(StagingReview).count() == 0
