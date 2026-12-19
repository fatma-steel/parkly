from contextlib import asynccontextmanager

from py_common.app_factory import create_service_app
from py_common.logging import get_logger

from services.notification_service.app.api.routes import repository, router
from services.notification_service.app.db.base import Base

app = create_service_app("notification-service", Base.metadata)
app.include_router(router)
app.include_router(router, prefix="/api/v1")

previous_lifespan = app.router.lifespan_context
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app_instance):
    async with previous_lifespan(app_instance):
        try:
            await repository.ensure_indexes()
        except Exception as exc:  # noqa: BLE001 - startup must remain available during datastore outages
            logger.warning(
                "mongo_indexes_not_created",
                error_type=type(exc).__name__,
                error=str(exc),
            )
        yield


app.router.lifespan_context = lifespan
