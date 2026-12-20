from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis
from app.db.session import get_db
from app.core.config import settings
router=APIRouter(tags=["operations"])
@router.get("/health")
async def health(): return {"status":"ok","service":"remo-api"}
@router.get("/ready")
async def ready(db:AsyncSession=Depends(get_db)):
    try:
        await db.execute(text("SELECT 1")); redis=Redis.from_url(settings.redis_url); await redis.ping(); await redis.aclose()
        return {"status":"ready","dependencies":{"postgres":"ok","redis":"ok"}}
    except Exception:
        raise HTTPException(503,"Service not ready")
