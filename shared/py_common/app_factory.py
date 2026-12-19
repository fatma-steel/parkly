"""FastAPI application factory used by each service."""

from contextlib import asynccontextmanager
import re

from fastapi import FastAPI, HTTPException

from .config import BaseServiceSettings, settings as default_settings
from .db import build_async_engine, engine
from .errors import register_error_handlers
from .logging import audit_middleware, configure_logging
from .middleware import RequestIdMiddleware
from .mongo import client, get_mongo_client


def _build_app(service_name: str, service_settings: BaseServiceSettings, metadata=None) -> FastAPI:
    service_engine = engine if service_settings is default_settings else build_async_engine(
        service_settings.database_url,
        service_settings=service_settings,
    )
    service_mongo_client = client if service_settings is default_settings else get_mongo_client(service_settings.mongo_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if metadata is not None and service_settings.auto_create_tables:
            if not re.fullmatch(r"[a-z_][a-z0-9_]*", service_settings.db_schema):
                raise RuntimeError("Invalid DB_SCHEMA")
            async with service_engine.begin() as connection:
                await connection.exec_driver_sql(f"CREATE SCHEMA IF NOT EXISTS {service_settings.db_schema}")
                await connection.run_sync(metadata.create_all)
        yield
        await service_engine.dispose()
        service_mongo_client.close()

    app = FastAPI(title=service_name.replace("-", " ").title(), version="0.1.0", lifespan=lifespan)
    configure_logging(service_settings.log_level)
    if service_settings.audit_enabled:
        app.middleware("http")(audit_middleware)
    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": service_name}

    @app.get("/ready", tags=["health"])
    async def ready() -> dict[str, str]:
        try:
            async with service_engine.connect() as connection:
                await connection.exec_driver_sql("SELECT 1")
            await service_mongo_client.admin.command("ping")
        except Exception as exc:
            raise HTTPException(status_code=503, detail="A required datastore is unavailable") from exc
        return {"status": "ready", "service": service_name}

    route_names = {"notification-service": "notifications", "reporting-service": "reports"}
    route_name = route_names.get(service_name, service_name.removesuffix("-service"))

    @app.get(f"/api/v1/{route_name}/", tags=[service_name])
    async def service_root() -> dict[str, str]:
        return {
            "service": service_name,
            "status": "started",
            "database_schema": service_settings.db_schema,
        }

    return app


def create_app(service_name: str, settings: BaseServiceSettings) -> FastAPI:
    """Create a standard FastAPI service application.

    Example::

        from py_common.app_factory import create_app
        from py_common.config import BaseServiceSettings

        app = create_app("billing-service", BaseServiceSettings())
    """

    return _build_app(service_name, settings)


def create_service_app(service_name: str, metadata=None) -> FastAPI:
    """Compatibility factory that also enables ORM table creation when configured."""

    return _build_app(service_name, default_settings, metadata)
