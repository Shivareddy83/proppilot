import json
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.models.entities import Tenant, User, Role, Permission, RefreshSession, OneTimeToken
from app.core.security import hash_password, verify_password, create_access_token, hash_token, new_refresh_token, new_opaque_token
from app.core.config import settings
from app.services.audit import audit

async def register(db: AsyncSession, data, request_id=None):
    existing_tenant = await db.scalar(
        select(Tenant).where(Tenant.slug == data.tenant_slug)
    )
    if existing_tenant:
        raise HTTPException(status_code=409, detail="Tenant slug already exists")

    tenant = Tenant(name=data.tenant_name, slug=data.tenant_slug)
    db.add(tenant)
    await db.flush()

    permissions = []
    for code in ("users:read", "users:write", "roles:write", "tenant:read"):
        permission = await db.scalar(
            select(Permission).where(Permission.code == code)
        )
        if permission is None:
            permission = Permission(
                code=code,
                description=code.replace(":", " "),
            )
            db.add(permission)
            await db.flush()
        permissions.append(code)

    owner_role = Role(
        tenant_id=tenant.id,
        name="Owner",
        description="Tenant owner",
        is_system=True,
        permissions=permissions,
    )

    # Set relationships while the User is still transient. Appending to an
    # unloaded relationship after flush can trigger implicit async I/O.
    user = User(
        tenant_id=tenant.id,
        email=data.email.lower(),
        name=data.full_name,
        password_hash=hash_password(data.password),
        is_verified=True,
        roles=[owner_role],
    )
    db.add(user)
    await db.flush()

    await audit(
        db,
        tenant.id,
        user.id,
        "tenant.registered",
        "tenant",
        tenant.id,
        request_id,
    )

    raw_refresh_token = new_refresh_token()
    db.add(
        RefreshSession(
            tenant_id=tenant.id,
            user_id=user.id,
            refresh_token_hash=hash_token(raw_refresh_token),
            expires_at=(
                datetime.now(timezone.utc)
                + timedelta(days=settings.refresh_token_days)
            ),
        )
    )

    await db.commit()
    await db.refresh(user)
    await db.refresh(tenant)
    return user, tenant, raw_refresh_token

async def login(db: AsyncSession,email: str,password: str,tenant_slug: str):
    tenant=await db.scalar(select(Tenant).where(Tenant.slug==tenant_slug,Tenant.is_active.is_(True)))
    user=await db.scalar(select(User).where(User.email==email.lower(),User.tenant_id==tenant.id)) if tenant else None
    if not user or not user.is_active or not verify_password(password,user.password_hash): raise HTTPException(401,"Invalid email, password, or tenant")
    raw=new_refresh_token(); db.add(RefreshSession(tenant_id=tenant.id,user_id=user.id,refresh_token_hash=hash_token(raw),expires_at=datetime.now(timezone.utc)+timedelta(days=settings.refresh_token_days)))
    await db.commit()
    return user,raw
def token_pair(user,refresh):
    return {"access_token":create_access_token(user_id=str(user.id),tenant_id=str(user.tenant_id),token_version=user.token_version),"refresh_token":refresh,"token_type":"bearer","expires_in":settings.access_token_minutes*60}
async def rotate_refresh(db: AsyncSession, raw: str):
    row=await db.scalar(select(RefreshSession).where(RefreshSession.refresh_token_hash==hash_token(raw)).with_for_update())
    now=datetime.now(timezone.utc)
    expires=row.expires_at if row and row.expires_at.tzinfo else (row.expires_at.replace(tzinfo=timezone.utc) if row else now)
    if not row or row.revoked_at or expires<=now: raise HTTPException(401,"Invalid refresh token")
    row.revoked_at=now
    user=await db.scalar(select(User).where(User.id==row.user_id,User.tenant_id==row.tenant_id,User.is_active.is_(True)))
    if not user: raise HTTPException(401,"Invalid refresh token")
    new_raw=new_refresh_token(); db.add(RefreshSession(user_id=user.id,tenant_id=user.tenant_id,token_hash=hash_token(new_raw),expires_at=now+timedelta(days=settings.refresh_token_days)))
    await db.commit(); return user,new_raw
async def revoke_refresh(db: AsyncSession, raw: str):
    row=await db.scalar(select(RefreshSession).where(RefreshSession.token_hash==hash_token(raw)))
    if row and not row.revoked_at: row.revoked_at=datetime.now(timezone.utc); await db.commit()
async def request_password_reset(db: AsyncSession,email: str,tenant_slug: str):
    tenant=await db.scalar(select(Tenant).where(Tenant.slug==tenant_slug))
    user=await db.scalar(select(User).where(User.tenant_id==tenant.id,User.email==email.lower())) if tenant else None
    # Generic response prevents account enumeration. Delivery is intentionally mocked in this foundation.
    if user:
        raw=new_opaque_token(); db.add(OneTimeToken(user_id=user.id,purpose="password_reset",token_hash=hash_token(raw),expires_at=datetime.now(timezone.utc)+timedelta(minutes=settings.password_reset_minutes))); await db.commit()
        if settings.mock_mode: return raw
    return None
async def confirm_password_reset(db: AsyncSession,raw: str,new_password: str):
    row=await db.scalar(select(OneTimeToken).where(OneTimeToken.token_hash==hash_token(raw),OneTimeToken.purpose=="password_reset").with_for_update())
    now=datetime.now(timezone.utc)
    expires=row.expires_at if row and row.expires_at.tzinfo else (row.expires_at.replace(tzinfo=timezone.utc) if row else now)
    if not row or row.used_at or expires<=now: raise HTTPException(400,"Invalid or expired reset token")
    user=await db.get(User,row.user_id); user.password_hash=hash_password(new_password); user.token_version+=1; row.used_at=now
    sessions=(await db.scalars(select(RefreshSession).where(RefreshSession.user_id==user.id,RefreshSession.revoked_at.is_(None)))).all()
    for s in sessions: s.revoked_at=now
    await db.commit()

async def accept_invitation(db: AsyncSession, raw: str, password: str):
    row=await db.scalar(select(OneTimeToken).where(OneTimeToken.token_hash==hash_token(raw),OneTimeToken.purpose=="invitation").with_for_update())
    now=datetime.now(timezone.utc)
    expires=row.expires_at if row and row.expires_at.tzinfo else (row.expires_at.replace(tzinfo=timezone.utc) if row else now)
    if not row or row.used_at or expires<=now: raise HTTPException(400,"Invalid or expired invitation")
    user=await db.get(User,row.user_id)
    if not user or user.is_active: raise HTTPException(400,"Invalid or expired invitation")
    user.password_hash=hash_password(password); user.is_active=True; user.is_verified=True; row.used_at=now
    await db.commit()
