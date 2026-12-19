FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/shared:/app

WORKDIR /app
COPY pyproject.toml ./
COPY shared/py_common shared/py_common
COPY services services
COPY gateway gateway
COPY infra/seed infra/seed
RUN pip install --no-cache-dir .

CMD ["sh", "-c", "cd /app/services/auth_service && alembic upgrade head && cd /app/services/parking_service && alembic upgrade head && cd /app/services/charging_service && alembic upgrade head && cd /app/services/billing_service && alembic upgrade head && cd /app/services/reporting_service && alembic upgrade head && cd /app && python infra/seed/seed_postgres.py && python infra/seed/seed_mongo.py"]
