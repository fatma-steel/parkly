"""Seed baseline parking and charging tariffs for local deployments."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from py_common.db import SessionFactory
from services.billing_service.app.db.models import Tariff


async def seed_billing_data() -> None:
    now = datetime.now(timezone.utc)
    valid_to = datetime(2099, 12, 31, tzinfo=timezone.utc)
    defaults = (
        ("DEFAULT_PARKING", "PARKING", 0.8333, 0.0),
        ("DEFAULT_CHARGING", "CHARGING", 0.0, 8.5),
    )
    async with SessionFactory() as session:
        for code, tariff_type, per_minute, per_kwh in defaults:
            exists = await session.scalar(select(Tariff.id).where(Tariff.code == code))
            if exists:
                continue
            session.add(
                Tariff(
                    id=str(uuid4()),
                    code=code,
                    type=tariff_type,
                    price_per_minute=per_minute,
                    price_per_kwh=per_kwh,
                    currency="TRY",
                    valid_from=now,
                    valid_to=valid_to,
                )
            )
        await session.commit()
