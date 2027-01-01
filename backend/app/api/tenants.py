from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user, require_permission
from app.db.session import get_db
from app.models.entities import Permission, Role, Tenant
from app.schemas.auth import TenantCreate, TenantOut
from app.services.audit import audit

router=APIRouter(prefix="/tenants",tags=["tenants"])
@router.post("",response_model=TenantOut,status_code=201)
async def create_tenant(data:TenantCreate,request:Request,user=Depends(current_user),db:AsyncSession=Depends(get_db)):
    if await db.scalar(select(Tenant).where(Tenant.slug==data.slug)): raise HTTPException(409,"Tenant slug already exists")
    tenant=Tenant(name=data.name,slug=data.slug); db.add(tenant); await db.flush()
    # This endpoint switches the authenticated account to the newly created tenant.
    user.tenant_id=tenant.id; user.roles.clear()
    perms=[p.code for p in (await db.scalars(select(Permission).where(Permission.code.in_(["users:read","users:write","roles:write","tenant:read"])))).all()]
    role=Role(tenant_id=tenant.id,name="Owner",description="Tenant owner",is_system=True,permissions=perms)
    user.roles.append(role)
    await audit(db,tenant.id,user.id,"tenant.created","tenant",tenant.id,request_id=getattr(request.state, "request_id", None))
    await db.commit(); return TenantOut(id=str(tenant.id),name=tenant.name,slug=tenant.slug)
@router.get("/me",response_model=TenantOut)
async def tenant_me(user=Depends(require_permission("tenant:read")),db:AsyncSession=Depends(get_db)):
    tenant=await db.scalar(select(Tenant).where(Tenant.id==user.tenant_id))
    if not tenant: raise HTTPException(404,"Tenant not found")
    return TenantOut(id=str(tenant.id),name=tenant.name,slug=tenant.slug)
