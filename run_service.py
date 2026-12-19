"""Run one service from the monorepo.

Examples:
    python run_service.py auth
    python run_service.py parking --reload
"""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "shared"))

import uvicorn


SERVICES = {
    "auth": "services.auth_service.app.main:app",
    "parking": "services.parking_service.app.main:app",
    "charging": "services.charging_service.app.main:app",
    "billing": "services.billing_service.app.main:app",
    "notification": "services.notification_service.app.main:app",
    "reporting": "services.reporting_service.app.main:app",
    "media": "services.media_service.app.main:app",
    "gateway": "gateway.app:app",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a Parking + EV service")
    parser.add_argument("service", choices=sorted(SERVICES))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    default_port = 8080 if args.service == "gateway" else 8000
    uvicorn.run(SERVICES[args.service], host=args.host, port=args.port or default_port, reload=args.reload)


if __name__ == "__main__":
    main()

