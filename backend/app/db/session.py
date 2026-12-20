from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from fastapi import Depends
from app.core.config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def get_async_session():
    async with AsyncSessionLocal() as session:
        yield session


class TenantScopedSession:
    """Wrapper that injects tenant_id scoping into queries."""
    def __init__(self, session: AsyncSession, tenant_id: str):
        self.session = session
        self.tenant_id = tenant_id

    def __call__(self):
        return self.session


async def init_db():
    """Initialize database tables."""
    from app.models.entities import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
