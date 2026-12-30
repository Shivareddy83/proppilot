from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db

router=APIRouter(tags=["operations"])
@router.get("/health")
async def health(): return {"status":"ok","service":"remo-api"}
@router.get("/ready")
async def ready(db:AsyncSession=Depends(get_db)):
    try:
        await db.execute(text("SELECT 1")); redis=Redis.from_url(settings.redis_url); await redis.ping(); await redis.aclose()
        return {"status":"ready","dependencies":{"postgres":"ok","redis":"ok"}}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(503,"Service not ready")
