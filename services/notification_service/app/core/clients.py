import httpx

from py_common.config import settings


async def billing_url() -> str:
    return settings.billing_service_url

