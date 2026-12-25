from api.schemas.review import ReviewCreate
from sources.base import ReviewSource


class ShopASource(ReviewSource):
    name = "shop_a"

    def to_review(self, raw: dict) -> ReviewCreate:
        return ReviewCreate(
            product_id=raw.get("product_id"),
            review_text=raw.get("review_text"),
            original_rating=raw.get("original_rating"),
            external_id=raw.get("external_id"),
            source=self.name,
        )