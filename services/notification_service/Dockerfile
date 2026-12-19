FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/shared:/app
WORKDIR /app
COPY --from=shared py_common /app/shared/py_common
COPY . /app/services/notification_service
RUN touch /app/services/__init__.py && pip install --no-cache-dir /app/services/notification_service
EXPOSE 8005
CMD ["sh", "-c", "uvicorn services.notification_service.app.main:app --host 0.0.0.0 --port ${PORT:-8005}"]


