FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/shared:/app
WORKDIR /app
COPY pyproject.toml ./
COPY sitecustomize.py ./
COPY shared/py_common shared/py_common
COPY services services
COPY gateway gateway
RUN pip install --no-cache-dir .
EXPOSE 8000
CMD ["uvicorn", "gateway.app:app", "--host", "0.0.0.0", "--port", "8000"]
