FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/shared:/app
WORKDIR /app
COPY --from=shared py_common /app/shared/py_common
COPY . /app/services/reporting_service
RUN touch /app/services/__init__.py && pip install --no-cache-dir /app/services/reporting_service
EXPOSE 8006
CMD ["sh", "-c", "uvicorn services.reporting_service.app.main:app --host 0.0.0.0 --port ${PORT:-8006}"]


