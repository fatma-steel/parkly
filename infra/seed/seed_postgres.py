"""Create service schemas/tables for a local development database."""

import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))

from py_common.config import settings
from py_common.db import engine
from services.auth_service.app.db.base import Base as AuthBase
from services.auth_service.app.db import models as _auth_models
from services.billing_service.app.db.base import Base as BillingBase
from services.billing_service.app.db import models as _billing_models
from services.charging_service.app.db.base import Base as ChargingBase
from services.charging_service.app.db import models as _charging_models
from services.parking_service.app.db.base import Base as ParkingBase
from services.parking_service.app.db import models as _parking_models
from services.auth_service.app.db.seed import seed_auth_data
from services.billing_service.app.db.seed import seed_billing_data


async def main() -> None:
    metadata_by_schema = {
        "auth": AuthBase.metadata,
        "parking": ParkingBase.metadata,
        "charging": ChargingBase.metadata,
        "billing": BillingBase.metadata,
    }
    async with engine.begin() as connection:
        for schema, metadata in metadata_by_schema.items():
            await connection.exec_driver_sql(f"CREATE SCHEMA IF NOT EXISTS {schema}")
            await connection.run_sync(metadata.create_all)
    await seed_auth_data()
    await seed_billing_data()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

