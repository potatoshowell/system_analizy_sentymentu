from abc import ABC, abstractmethod
from api.schemas.review import ReviewCreate


class ReviewSource(ABC):
    """Wspólny interfejs: zamienia dane z dowolnego źródła na ReviewCreate."""

    name: str

    @abstractmethod
    def to_review(self, raw: dict) -> ReviewCreate:
        ...