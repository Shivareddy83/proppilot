from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.entities import User, Role


security = HTTPBearer(auto_error=False)


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(payload["sub"])
        tenant_id = UUID(payload["tenant_id"])
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
        )

    statement = (
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(
            User.id == user_id,
            User.tenant_id == tenant_id,
            User.is_active.is_(True),
        )
    )
    user = await db.scalar(statement)

    if user is None or user.token_version != payload.get("ver", 0):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
        )

    return user


def require_permission(code: str):
    async def checker(user: User = Depends(current_user)):
        has_permission = any(
            permission.code == code
            for role in user.roles
            for permission in role.permissions
        )
        if not has_permission:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return checker


get_current_user = current_user
