from fastapi import APIRouter, Depends
from services.media_service.app.dependencies import operator_user
from services.media_service.app.db.repositories.media import MediaRepository
from services.media_service.app.schemas.media import Media, MediaCreate
from services.media_service.app.services.media import MediaService

router = APIRouter(prefix="/api/v1/media", tags=["media"])
service = MediaService(MediaRepository())


@router.post("", response_model=Media, dependencies=[Depends(operator_user)])
async def create_media(data: MediaCreate):
    return await service.create(data)

