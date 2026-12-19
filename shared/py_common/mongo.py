"""Motor client factory and a small repository abstraction."""

from typing import Any, Iterable, Mapping

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection

from .config import settings


def get_mongo_client(uri: str, **kwargs: Any) -> AsyncIOMotorClient:
    """Create a Motor client.

    Example::

        client = get_mongo_client("mongodb://localhost:27017")
        database = client["parking_ev"]
    """

    kwargs.setdefault("serverSelectionTimeoutMS", 3000)
    return AsyncIOMotorClient(uri, **kwargs)


client = get_mongo_client(settings.mongo_url)
database = client[settings.mongo_db]


class BaseMongoRepository:
    """Common CRUD and aggregation methods for a Mongo collection."""

    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self.collection = collection

    async def find(
        self,
        filter: Mapping[str, Any] | None = None,
        *,
        skip: int = 0,
        limit: int = 0,
        sort: Iterable[tuple[str, int]] | None = None,
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(dict(filter or {})).skip(skip)
        if limit:
            cursor = cursor.limit(limit)
        if sort:
            cursor = cursor.sort(list(sort))
        return await cursor.to_list(length=limit or 1000)

    async def find_one(self, filter: Mapping[str, Any]) -> dict[str, Any] | None:
        return await self.collection.find_one(dict(filter))

    async def insert_one(self, document: Mapping[str, Any]) -> Any:
        result = await self.collection.insert_one(dict(document))
        return result.inserted_id

    async def update_one(
        self,
        filter: Mapping[str, Any],
        update: Mapping[str, Any],
        *,
        upsert: bool = False,
    ) -> Any:
        return await self.collection.update_one(dict(filter), dict(update), upsert=upsert)

    async def delete_one(self, filter: Mapping[str, Any]) -> Any:
        return await self.collection.delete_one(dict(filter))

    async def aggregate(self, pipeline: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
        return await self.collection.aggregate([dict(stage) for stage in pipeline]).to_list(length=1000)

    async def ensure_indexes(self, indexes: list[Any]) -> list[str]:
        """Create indexes from Motor/PyMongo index definitions."""

        return await self.collection.create_indexes(indexes)


async def check_mongo() -> None:
    await client.admin.command("ping")
