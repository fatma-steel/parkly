from py_common.app_factory import create_service_app
from services.reporting_service.app.api.routes import router
from services.reporting_service.app.db.base import Base

app = create_service_app('reporting-service', Base.metadata)
app.include_router(router)
app.include_router(router, prefix="/api/v1")
