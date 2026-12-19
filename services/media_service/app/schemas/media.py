from datetime import datetime
from pydantic import BaseModel, HttpUrl


class MediaCreate(BaseModel):
    entity_type: str
    entity_id: str
    url: HttpUrl
    content_type: str = "image/jpeg"


class Media(MediaCreate):
    id: str
    created_at: datetime

