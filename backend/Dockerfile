FROM python:3.12-slim
WORKDIR /srv/remo
COPY pyproject.toml ./
COPY . .
RUN pip install --no-cache-dir .
CMD ["sh", "-c", "alembic upgrade head || true && celery -A app.workers.celery_app worker --loglevel=info --detach && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
