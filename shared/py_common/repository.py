from typing import Generic, TypeVar

T = TypeVar("T")


class InMemoryRepository(Generic[T]):
    """Repository useful for local development and isolated service tests."""

    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    async def add(self, item: T, item_id: str) -> T:
        self._items[item_id] = item
        return item

    async def get(self, item_id: str) -> T | None:
        return self._items.get(item_id)

    async def list(self) -> list[T]:
        return list(self._items.values())

