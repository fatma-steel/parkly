"""Async SQLAlchemy engine and FastAPI session dependency."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from .config import BaseServiceSettings, settings


def build_async_engine(
    url: str,
    *,
    service_settings: BaseServiceSettings = settings,
) -> AsyncEngine:
    """Build an async SQLAlchemy engine with service schema search path.

    Example::

        engine = build_async_engine("postgresql+asyncpg://user:pass@localhost/db")
    """

    connect_args = {}
    if url.startswith("postgresql"):
        connect_args["server_settings"] = {"search_path": service_settings.db_schema}
    return create_async_engine(url, pool_pre_ping=True, connect_args=connect_args)


engine = build_async_engine(settings.database_url)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield one transaction-scoped async session for a FastAPI request.

    Example::

        @router.get("/items")
        async def items(session: AsyncSession = Depends(get_session)):
            ...
    """

    async with SessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_database() -> None:
    async with engine.connect() as connection:
        await connection.exec_driver_sql("SELECT 1")
