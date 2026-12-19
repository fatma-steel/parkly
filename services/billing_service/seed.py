"""Run default billing tariff seed."""

import asyncio

from services.billing_service.app.db.seed import seed_billing_data


if __name__ == "__main__":
    asyncio.run(seed_billing_data())
