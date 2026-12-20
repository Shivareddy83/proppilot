from celery import Celery
from app.core.config import settings
celery=Celery("remo",broker=settings.redis_url,backend=settings.redis_url)
celery.conf.update(task_serializer="json",accept_content=["json"],result_serializer="json",timezone="Asia/Kolkata",enable_utc=True,task_acks_late=True,worker_prefetch_multiplier=1)
