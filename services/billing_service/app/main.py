from py_common.app_factory import create_service_app
from services.billing_service.app.api.routes import router
from services.billing_service.app.db.base import Base
from services.billing_service.app.db import models  # noqa: F401

app = create_service_app('billing-service', Base.metadata)
app.include_router(router)
app.include_router(router, prefix="/api/v1")
