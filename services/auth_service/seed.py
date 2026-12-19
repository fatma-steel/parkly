"""Run auth seed data.

Usage::

    python -m services.auth_service.seed
"""

import asyncio

from services.auth_service.app.db.seed import seed_auth_data


if __name__ == "__main__":
    asyncio.run(seed_auth_data())

