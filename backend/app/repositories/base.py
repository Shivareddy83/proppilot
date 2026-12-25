from typing import Generic, List, Optional, TypeVar, Type
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import Project, Lead, CallLog, SiteVisit, User


T = TypeVar("T")

class BaseRepository(Generic[T]):
    """Base repository with common CRUD operations."""
    def __init__(self, db: Optional[AsyncSession] = None, tenant_id: Optional[UUID] = None):
        self.db = db
        self.tenant_id = tenant_id

    async def get_by_id(self, model_cls, id: UUID):
        """Get a record by ID with tenant scoping."""
        stmt = select(model_cls).where(model_cls.id == id, model_cls.tenant_id == self.tenant_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_tenant(self, model_cls) -> List:
        """Get all records for the tenant."""
        stmt = select(model_cls).where(model_cls.tenant_id == self.tenant_id).order_by(model_cls.created_at.desc())
        result = await self.db.execute(stmt)
        return result.scalars().all()


class UserRepository:
    def __init__(self, db: AsyncSession, tenant_id: UUID): self.db, self.tenant_id = db, tenant_id
    async def get(self, user_id: UUID):
        return await self.db.scalar(select(User).where(User.id == user_id, User.tenant_id == self.tenant_id))
    async def list(self, offset: int=0, limit: int=100):
        return list((await self.db.scalars(select(User).where(User.tenant_id == self.tenant_id).offset(offset).limit(min(limit,100)))).all())
