from contextlib import asynccontextmanager
import inspect

from py_common.app_factory import create_service_app
from services.charging_service.app.api.routes import router, service
from services.charging_service.app.db.base import Base
from services.charging_service.app.db import models  # noqa: F401

app = create_service_app('charging-service', Base.metadata)
app.include_router(router)
app.include_router(router, prefix="/api/v1")

onceki_lifespan = app.router.lifespan_context


@asynccontextmanager
async def lifespan(app_):
    async with onceki_lifespan(app_):
        yield
    sonuc = service.close()
    if inspect.isawaitable(sonuc):
        await sonuc


app.router.lifespan_context = lifespan