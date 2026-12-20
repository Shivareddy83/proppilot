from app.workers.celery_app import celery
@celery.task(name="remo.health_check")
def health_check(): return {"status":"ok"}
