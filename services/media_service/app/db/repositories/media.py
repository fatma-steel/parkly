from datetime import datetime, timezone
from uuid import uuid4
from py_common.mongo import database
from services.media_service.app.schemas.media import Media, MediaCreate


class MediaRepository:
    async def add(self, data: MediaCreate) -> Media:
        item = Media(id=str(uuid4()), created_at=datetime.now(timezone.utc), **data.model_dump())
        try:
            await database.incident_media.insert_one(item.model_dump(mode="json"))
        except Exception:
            pass
        return item

