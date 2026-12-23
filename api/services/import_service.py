import csv
import io

from pydantic import ValidationError
from sqlalchemy.orm import Session

from api.services.sentiment_service import ProductNotFoundError, SentimentService
from sources.base import ReviewSource


class InvalidFileError(Exception):
    """Plik nie da się odczytać jako CSV (złe kodowanie znaków)."""


def read_csv(content: bytes) -> list[dict]:
    """Zamienia plik CSV na listę słowników; kluczami są nazwy z nagłówka."""

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InvalidFileError("Plik musi być zapisany w UTF-8 (w Excelu: „CSV UTF-8 (rozdzielany przecinkami)”).")

    first_line = text.split("\n", 1)[0]

    try:
        dialect = csv.Sniffer().sniff(first_line, delimiters=",;")
    except csv.Error:
        raise InvalidFileError("Nie można wykryć formatu pliku CSV.")

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    return [{key: value or None for key, value in row.items()} for row in reader]


def import_reviews(db: Session, source: ReviewSource, rows: list[dict]) -> dict:
    """Dodaje poprawne wiersze do kolejki, a błędne zwraca z numerem i powodem."""
    accepted = 0
    rejected = []

    for row_number, raw in enumerate(rows, start=2):
        try:
            review_data = source.to_review(raw)
            SentimentService.create_review(db, review_data)
            accepted += 1
        except ValidationError as e:
            error = e.errors()[0]
            rejected.append({"row": row_number, "reason": f"{error['loc'][0]}: {error['msg']}"})
        except ProductNotFoundError as e:
            rejected.append({"row": row_number, "reason": str(e)})

    return {"accepted": accepted, "rejected": rejected}




