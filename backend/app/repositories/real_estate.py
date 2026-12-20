"""
PropMental - Tenant-Scoped Repositories

SQLAlchemy 2.0 async repositories for real estate entities.
Every query enforces `tenant_id` from the authenticated user's JWT token.
No client-supplied tenant_id may grant access.
"""

from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import TenantScopedSession
from app.models.entities import Project, Lead, CallLog, SiteVisit
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    """Tenant-scoped repository for Project model."""

    async def get_by_id(self, session: AsyncSession, id: UUID, *, tenant_id: UUID) -> Optional[Project]:
        """Get a project by ID with tenant scoping."""
        stmt = select(Project).where(Project.id == id, Project.tenant_id == tenant_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_tenant(self, session: AsyncSession, *, tenant_id: UUID) -> List[Project]:
        """Get all projects for a tenant."""
        stmt = select(Project).where(Project.tenant_id == tenant_id).order_by(Project.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_with_lead_count(self, session: AsyncSession, *, tenant_id: UUID) -> List[dict]:
        """Get projects with lead counts for analytics."""
        from sqlalchemy import func
        stmt = select(
            Project,
            func.count(Lead.id).label("lead_count")
        ).outerjoin(Lead, Lead.project_id == Project.id and Lead.tenant_id == Project.tenant_id).where(
            Project.tenant_id == tenant_id
        ).group_by(Project.id).order_by(Project.created_at.desc())
        result = await session.execute(stmt)
        return [
            {
                "project": row[0],
                "lead_count": row[1] or 0,
            }
            for row in result.all()
        ]

    async def search(self, session: AsyncSession, *, tenant_id: UUID, name_filter: Optional[str] = None) -> List[Project]:
        """Search projects by name within tenant."""
        stmt = select(Project).where(Project.tenant_id == tenant_id)
        if name_filter:
            stmt = stmt.where(Project.name.ilike(f"%{name_filter}%"))
        stmt = stmt.order_by(Project.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()


class LeadRepository(BaseRepository[Lead]):
    """Tenant-scoped repository for Lead model."""

    async def get_by_id(self, session: AsyncSession, id: UUID, *, tenant_id: UUID) -> Optional[Lead]:
        """Get a lead by ID with tenant scoping."""
        stmt = select(Lead).where(Lead.id == id, Lead.tenant_id == tenant_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_tenant(self, session: AsyncSession, *, tenant_id: UUID) -> List[Lead]:
        """Get all leads for a tenant."""
        stmt = select(Lead).where(Lead.tenant_id == tenant_id).order_by(Lead.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_project(self, session: AsyncSession, *, project_id: UUID, tenant_id: UUID) -> List[Lead]:
        """Get all leads for a project within tenant."""
        stmt = select(Lead).where(
            Lead.project_id == project_id, Lead.tenant_id == tenant_id
        ).order_by(Lead.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_hot_leads(self, session: AsyncSession, *, tenant_id: UUID) -> List[Lead]:
        """Get leads with AI intent score >= 75 (hot leads)."""
        stmt = select(Lead).where(
            Lead.tenant_id == tenant_id,
            Lead.ai_intent_score >= 75,
            Lead.status.in_(["New", "Contacted", "Qualified", "SiteVisitBooked"]),
        ).order_by(Lead.ai_intent_score.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_source(self, session: AsyncSession, *, tenant_id: UUID, source: str) -> List[Lead]:
        """Get leads by source within tenant."""
        stmt = select(Lead).where(
            Lead.tenant_id == tenant_id,
            Lead.source == source,
        ).order_by(Lead.ai_intent_score.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def search_by_intent(self, session: AsyncSession, *, tenant_id: UUID, min_score: int = 50) -> List[Lead]:
        """Search leads by minimum AI intent score."""
        stmt = select(Lead).where(
            Lead.tenant_id == tenant_id,
            Lead.ai_intent_score >= min_score,
        ).order_by(Lead.ai_intent_score.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_language(self, session: AsyncSession, *, tenant_id: UUID, language: str) -> List[Lead]:
        """Get leads by preferred language."""
        stmt = select(Lead).where(
            Lead.tenant_id == tenant_id,
            Lead.preferred_language == language,
        ).order_by(Lead.ai_intent_score.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_status_counts(self, session: AsyncSession, *, tenant_id: UUID) -> dict:
        """Get lead status counts for a tenant."""
        from sqlalchemy import func
        stmt = select(
            Lead.status, func.count(Lead.id)
        ).where(Lead.tenant_id == tenant_id).group_by(Lead.status)
        result = await session.execute(stmt)
        return {row[0]: row[1] for row in result.all()}


class CallLogRepository(BaseRepository[CallLog]):
    """Tenant-scoped repository for CallLog model."""

    async def get_by_id(self, session: AsyncSession, id: UUID, *, tenant_id: UUID) -> Optional[CallLog]:
        """Get a call log by ID with tenant scoping."""
        stmt = select(CallLog).where(CallLog.id == id, CallLog.tenant_id == tenant_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_tenant(self, session: AsyncSession, *, tenant_id: UUID) -> List[CallLog]:
        """Get all call logs for a tenant."""
        stmt = select(CallLog).where(CallLog.tenant_id == tenant_id).order_by(CallLog.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_lead(self, session: AsyncSession, *, lead_id: UUID, tenant_id: UUID) -> List[CallLog]:
        """Get all call logs for a lead within tenant."""
        stmt = select(CallLog).where(
            CallLog.lead_id == lead_id, CallLog.tenant_id == tenant_id
        ).order_by(CallLog.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_channel(self, session: AsyncSession, *, tenant_id: UUID, channel: str) -> List[CallLog]:
        """Get call logs by channel (Voice/WhatsApp)."""
        stmt = select(CallLog).where(
            CallLog.tenant_id == tenant_id,
            CallLog.channel == channel,
        ).order_by(CallLog.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_language(self, session: AsyncSession, *, tenant_id: UUID, language: str) -> List[CallLog]:
        """Get call logs by language used."""
        stmt = select(CallLog).where(
            CallLog.tenant_id == tenant_id,
            CallLog.language_used == language,
        ).order_by(CallLog.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_latest(self, session: AsyncSession, *, tenant_id: UUID, limit: int = 10) -> List[CallLog]:
        """Get latest call logs for a tenant."""
        stmt = select(CallLog).where(CallLog.tenant_id == tenant_id).order_by(
            CallLog.created_at.desc()
        ).limit(limit)
        result = await session.execute(stmt)
        return result.scalars().all()


class SiteVisitRepository(BaseRepository[SiteVisit]):
    """Tenant-scoped repository for SiteVisit model."""

    async def get_by_id(self, session: AsyncSession, id: UUID, *, tenant_id: UUID) -> Optional[SiteVisit]:
        """Get a site visit by ID with tenant scoping."""
        stmt = select(SiteVisit).where(
            SiteVisit.id == id, SiteVisit.tenant_id == tenant_id
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_tenant(self, session: AsyncSession, *, tenant_id: UUID) -> List[SiteVisit]:
        """Get all site visits for a tenant."""
        stmt = select(SiteVisit).where(SiteVisit.tenant_id == tenant_id).order_by(
            SiteVisit.scheduled_at.desc()
        )
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_upcoming(self, session: AsyncSession, *, tenant_id: UUID) -> List[SiteVisit]:
        """Get upcoming scheduled site visits."""
        from datetime import datetime
        stmt = select(SiteVisit).where(
            SiteVisit.tenant_id == tenant_id,
            SiteVisit.scheduled_at > datetime.utcnow(),
            SiteVisit.status == "Scheduled",
        ).order_by(SiteVisit.scheduled_at.asc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_by_lead(self, session: AsyncSession, *, lead_id: UUID, tenant_id: UUID) -> Optional[SiteVisit]:
        """Get site visit for a lead within tenant."""
        stmt = select(SiteVisit).where(
            SiteVisit.lead_id == lead_id, SiteVisit.tenant_id == tenant_id
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_project(self, session: AsyncSession, *, project_id: UUID, tenant_id: UUID) -> List[SiteVisit]:
        """Get site visits for a project within tenant."""
        stmt = select(SiteVisit).where(
            SiteVisit.project_id == project_id, SiteVisit.tenant_id == tenant_id
        ).order_by(SiteVisit.scheduled_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_status_counts(self, session: AsyncSession, *, tenant_id: UUID) -> dict:
        """Get site visit status counts for a tenant."""
        from sqlalchemy import func
        stmt = select(
            SiteVisit.status, func.count(SiteVisit.id)
        ).where(SiteVisit.tenant_id == tenant_id).group_by(SiteVisit.status)
        result = await session.execute(stmt)
        return {row[0]: row[1] for row in result.all()}

    async def get_scheduled_visits(
        self, session: AsyncSession, *, tenant_id: UUID
    ) -> List[SiteVisit]:
        """Get all scheduled site visits."""
        stmt = select(SiteVisit).where(
            SiteVisit.tenant_id == tenant_id,
            SiteVisit.status == "Scheduled",
        ).order_by(SiteVisit.scheduled_at.asc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_completed(self, session: AsyncSession, *, tenant_id: UUID) -> List[SiteVisit]:
        """Get completed site visits."""
        stmt = select(SiteVisit).where(
            SiteVisit.tenant_id == tenant_id,
            SiteVisit.status == "Completed",
        ).order_by(SiteVisit.scheduled_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_no_shows(self, session: AsyncSession, *, tenant_id: UUID) -> List[SiteVisit]:
        """Get no-show site visits."""
        stmt = select(SiteVisit).where(
            SiteVisit.tenant_id == tenant_id,
            SiteVisit.status == "NoShow",
        ).order_by(SiteVisit.scheduled_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()