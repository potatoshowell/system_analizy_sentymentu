from api.schemas.review import ReviewCreate
from sources.base import ReviewSource


class ShopBSource(ReviewSource):
    name = "shop_b"

    def to_review(self, raw: dict) -> ReviewCreate:
        return ReviewCreate(
            product_id=raw.get("produkt"),
            review_text=raw.get("komentarz"),
            original_rating=raw.get("gwiazdki"),
            external_id=raw.get("id_opinii"),
            source=self.name,
        )