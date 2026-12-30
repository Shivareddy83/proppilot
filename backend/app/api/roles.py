from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.db.session import get_db
from app.models.entities import Permission, Role
from app.schemas.auth import RoleCreate

router = APIRouter(prefix="/roles", tags=["roles"])

@router.post("", status_code=201)
async def create_role(
    data: RoleCreate,
    user=Depends(require_permission("roles:write")),
    db: AsyncSession = Depends(get_db),
):
    if await db.scalar(select(Role).where(Role.tenant_id == user.tenant_id, Role.name == data.name)):
        raise HTTPException(409, "Role already exists")
    perms = list((await db.scalars(select(Permission).where(Permission.code.in_(data.permission_codes)))).all()) if data.permission_codes else []
    if len(perms) != len(set(data.permission_codes)):
        raise HTTPException(422, "Unknown permission code")
    role = Role(tenant_id=user.tenant_id, name=data.name, description=data.description, permissions=perms)
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return {"id": str(role.id), "name": role.name, "permissions": [p.code for p in role.permissions]}

@router.get("")
async def list_roles(
    user=Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.scalars(select(Role).where(Role.tenant_id == user.tenant_id))).all()
    return [{"id": str(r.id), "name": r.name, "permissions": [p.code for p in r.permissions]} for r in rows]
