from py_common.app_factory import create_service_app
from services.media_service.app.api.routes import router
from services.media_service.app.db.base import Base

app = create_service_app('media-service', Base.metadata)
app.include_router(router)
