from services.media_service.app.db.repositories.media import MediaRepository
from services.media_service.app.schemas.media import Media, MediaCreate


class MediaService:
    def __init__(self, repo: MediaRepository) -> None:
        self.repo = repo

    async def create(self, data: MediaCreate) -> Media:
        return await self.repo.add(data)

