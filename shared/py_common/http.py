"""Async HTTP helpers for service-to-service communication."""

import asyncio
from typing import Any

import httpx

from .config import BaseServiceSettings, settings
from .logging import request_id


def get_http_client(
    *,
    timeout: float = 5.0,
    settings: BaseServiceSettings = settings,
) -> httpx.AsyncClient:
    """Create an async HTTP client with connect/read timeouts.

    Example::

        client = get_http_client()
        response = await client.get("http://billing-service:8000/health")
        await client.aclose()
    """

    del settings  # Reserved for future service-specific transport settings.
    return httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=min(timeout, 2.0)))


class ServiceClient:
    """HTTP client with bounded retries and request-id propagation."""

    def __init__(
        self,
        base_url: str,
        *,
        client: httpx.AsyncClient | None = None,
        timeout: float = 5.0,
        retries: int = 2,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = client or get_http_client(timeout=timeout)
        self.retries = max(0, retries)
        self._owns_client = client is None

    async def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = dict(kwargs.pop("headers", {}) or {})
        headers.setdefault("x-request-id", request_id.get())
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                response = await self.client.request(method, url, headers=headers, **kwargs)
                if response.status_code >= 500 and attempt < self.retries:
                    await asyncio.sleep(0.1 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response
            except (httpx.TimeoutException, httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_error = exc
                if attempt < self.retries:
                    await asyncio.sleep(0.1 * (attempt + 1))
                    continue
                raise
        raise last_error or RuntimeError("service request failed")

    async def get(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("POST", path, **kwargs)

    async def put(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("PUT", path, **kwargs)

    async def delete(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("DELETE", path, **kwargs)

    async def aclose(self) -> None:
        if self._owns_client:
            await self.client.aclose()


def create_http_client() -> httpx.AsyncClient:
    """Compatibility alias for older service modules."""

    return get_http_client()
