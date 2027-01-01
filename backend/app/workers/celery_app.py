from celery import Celery

from app.core.config import settings

# Determine if we should use eager mode (no Redis needed)
_always_eager = (
    settings.environment == "development"
    or not settings.redis_url
    or settings.redis_url == "redis://localhost:6379/0"
)

celery = Celery(
    "remo",
    broker=settings.redis_url if not _always_eager else "redis://localhost:6379/0",
    backend=settings.redis_url if not _always_eager else "redis://localhost:6379/0",
)
celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    always_eager=_always_eager,
)