import httpx

from .config import settings
from .http_client import request_with_retry


class BillingClient:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self.client = client or httpx.AsyncClient(timeout=httpx.Timeout(5, connect=2))
        self._owned = client is None

    async def calculate_charging_fee(self, quantity: float, tariff_id: str | None = None) -> dict:
        response = await request_with_retry(
            self.client,
            "POST",
            f"{settings.billing_service_url}/api/v1/billing/charging-fee/calc",
            json={"quantity": quantity, "tariff_id": tariff_id},
        )
        return response.json()

    async def close(self) -> None:
        if self._owned:
            await self.client.aclose()

