from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AuditLog


async def audit(
    db: AsyncSession,
    tenant_id,
    actor_id,
    action: str,
    resource_type: str,
    resource_id=None,
    request_id=None,
    details=None,
):
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_user_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
            request_id=request_id,
            details=details or {},
        )
    )