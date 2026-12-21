from sources.base import ReviewSource
from sources.shop_a import ShopASource
from sources.shop_b import ShopBSource

SOURCES: dict[str, ReviewSource] = {
    "shop_a": ShopASource(),
    "shop_b": ShopBSource(),
}


def get_source(name: str) -> ReviewSource | None:
    """Zwraca adapter o podanej nazwie albo None, gdy takiego nie ma."""
    return SOURCES.get(name)