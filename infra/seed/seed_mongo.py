"""Create MongoDB collections used by notification, media and audit flows."""

import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))

from py_common.mongo import client, database


COLLECTIONS = [
    "charging_telemetry", "session_logs", "notifications", "audit_logs",
    "incident_media", "user_preferences", "station_photos", "connector_metadata",
    "support_tickets", "report_exports", "parking_events", "billing_events",
    "auth_events", "reservation_history", "charger_health", "payment_webhooks",
    "email_outbox", "sms_outbox", "vehicle_metadata", "rate_limit_events",
]


async def main() -> None:
    existing = await database.list_collection_names()
    for name in COLLECTIONS:
        if name not in existing:
            await database.create_collection(name)
    await database.audit_logs.create_index("created_at")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())

