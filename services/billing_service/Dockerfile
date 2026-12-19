FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/shared:/app
WORKDIR /app
COPY --from=shared py_common /app/shared/py_common
COPY . /app/services/billing_service
RUN touch /app/services/__init__.py && pip install --no-cache-dir /app/services/billing_service
EXPOSE 8004
CMD ["sh", "-c", "uvicorn services.billing_service.app.main:app --host 0.0.0.0 --port ${PORT:-8004}"]


