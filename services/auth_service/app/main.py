from py_common.app_factory import create_service_app
from services.auth_service.app.api.routes import router
from services.auth_service.app.db.base import Base
from services.auth_service.app.db import models  # noqa: F401

app = create_service_app('auth-service', Base.metadata)
app.include_router(router)
app.include_router(router, prefix="/api/v1")
