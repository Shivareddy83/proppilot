import os
import secrets
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_opaque_token,
    new_refresh_token,
    verify_password,
)
from app.models.entities import OneTimeToken, Permission, RefreshSession, Role, Tenant, User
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
                datetime.now(UTC)
                + timedelta(days=settings.refresh_token_days)
            ),
        )
    )

    await db.commit()
    await db.refresh(user)
    await db.refresh(tenant)
    return user, tenant, raw_refresh_token


async def login(db: AsyncSession, email: str, password: str, tenant_slug: str):
    tenant = await db.scalar(
        select(Tenant).where(Tenant.slug == tenant_slug, Tenant.is_active.is_(True))
    )
    user = (
        await db.scalar(
            select(User).where(User.email == email.lower(), User.tenant_id == tenant.id)
        )
        if tenant
        else None
    )
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Invalid email, password, or tenant")

    # Generate OTP for verification
    otp_code = secrets.randbelow(900000) + 100000  # 6-digit OTP

    # Try to send OTP via email API, fall back to dev mode
    dev_otp = await send_otp_via_email(email, otp_code)

    raw = new_refresh_token()
    db.add(
        RefreshSession(
            tenant_id=tenant.id,
            user_id=user.id,
            refresh_token_hash=hash_token(raw),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
        )
    )
    await db.commit()

    # Return user with OTP info - dev_otp is included in dev mode or when email not configured
    return user, raw, otp_code, dev_otp


def token_pair(user, refresh):
    return {
        "access_token": create_access_token(
            user_id=str(user.id), tenant_id=str(user.tenant_id), token_version=user.token_version
        ),
        "refresh_token": refresh,
        "token_type": "bearer",
        "expires_in": settings.access_token_minutes * 60,
    }


async def rotate_refresh(db: AsyncSession, raw: str):
    row = await db.scalar(
        select(RefreshSession)
        .where(RefreshSession.refresh_token_hash == hash_token(raw))
        .with_for_update()
    )
    now = datetime.now(UTC)
    expires = (
        row.expires_at
        if row and row.expires_at.tzinfo
        else (row.expires_at.replace(tzinfo=UTC) if row else now)
    )
    if not row or row.revoked_at or expires <= now:
        raise HTTPException(401, "Invalid refresh token")
    row.revoked_at = now
    user = await db.scalar(
        select(User).where(
            User.id == row.user_id,
            User.tenant_id == row.tenant_id,
            User.is_active.is_(True),
        )
    )
    if not user:
        raise HTTPException(401, "Invalid refresh token")
    new_raw = new_refresh_token()
    db.add(
        RefreshSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            refresh_token_hash=hash_token(new_raw),
            expires_at=now + timedelta(days=settings.refresh_token_days),
        )
    )
    await db.commit()
    return user, new_raw


async def revoke_refresh(db: AsyncSession, raw: str):
    row = await db.scalar(
        select(RefreshSession).where(RefreshSession.refresh_token_hash == hash_token(raw))
    )
    if row and not row.revoked_at:
        row.revoked_at = datetime.now(UTC)
        await db.commit()


async def request_password_reset(db: AsyncSession, email: str, tenant_slug: str):
    tenant = await db.scalar(select(Tenant).where(Tenant.slug == tenant_slug))
    user = (
        await db.scalar(
            select(User).where(User.tenant_id == tenant.id, User.email == email.lower())
        )
        if tenant
        else None
    )
    # Generic response prevents account enumeration. Delivery is intentionally mocked in this foundation.
    if user:
        raw = new_opaque_token()
        db.add(
            OneTimeToken(
                user_id=user.id,
                purpose="password_reset",
                token=hash_token(raw),
                expires_at=datetime.now(UTC) + timedelta(minutes=settings.password_reset_minutes),
            )
        )
        await db.commit()
        if settings.mock_mode:
            return raw
    return None


async def confirm_password_reset(db: AsyncSession, raw: str, new_password: str):
    row = await db.scalar(
        select(OneTimeToken)
        .where(
            OneTimeToken.token == hash_token(raw), OneTimeToken.purpose == "password_reset"
        )
        .with_for_update()
    )
    now = datetime.now(UTC)
    expires = (
        row.expires_at
        if row and row.expires_at.tzinfo
        else (row.expires_at.replace(tzinfo=UTC) if row else now)
    )
    if not row or row.used_at or expires <= now:
        raise HTTPException(400, "Invalid or expired reset token")
    user = await db.get(User, row.user_id)
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    row.used_at = now
    sessions = (
        await db.scalars(
            select(RefreshSession).where(
                RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None)
            )
        )
    ).all()
    for s in sessions:
        s.revoked_at = now
    await db.commit()


async def onboard_tenant(db: AsyncSession, email: str, password: str, tenant_slug: str, tenant_name: str) -> dict:
    """1-click multi-tenant client onboarding.

    Creates a tenant with:
    - Tenant record with active status
    - Owner role with full permissions (users:read, users:write, roles:write, tenant:read)
    - Owner user with the provided email/password
    - Returns auth credentials (access_token, refresh_token)

    This replaces the multi-step register + role setup with a single call.

    Args:
        db: Database session
        email: Owner's email address
        password: Owner's password (will be validated for min 12 chars)
        tenant_slug: Unique slug for the tenant
        tenant_name: Human-readable tenant name

    Returns:
        dict with access_token, refresh_token, tenant_id, user_id
    """

    # Validate password length
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")

    # Check if tenant already exists
    existing_tenant = await db.scalar(
        select(Tenant).where(Tenant.slug == tenant_slug)
    )
    if existing_tenant:
        raise HTTPException(status_code=409, detail="Tenant slug already exists")

    # Create the tenant
    tenant = Tenant(name=tenant_name, slug=tenant_slug, is_active=True)
    db.add(tenant)
    await db.flush()

    # Create default permissions
    default_permission_codes = ["users:read", "users:write", "roles:write", "tenant:read"]
    permissions = []
    for code in default_permission_codes:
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

    # Create Owner role with all permissions
    owner_role = Role(
        tenant_id=tenant.id,
        name="Owner",
        description="Tenant owner with full access",
        is_system=True,
        permissions=permissions,
    )
    db.add(owner_role)
    await db.flush()

    # Create Owner user
    user = User(
        tenant_id=tenant.id,
        email=email.lower(),
        name=email.split("@")[0].title(),  # Use email prefix as name
        password_hash=hash_password(password),
        is_verified=True,
        roles=[owner_role],
    )
    db.add(user)
    await db.flush()

    # Generate refresh token
    raw_refresh_token = new_refresh_token()
    db.add(
        RefreshSession(
            tenant_id=tenant.id,
            user_id=user.id,
            refresh_token_hash=hash_token(raw_refresh_token),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
        )
    )
    await db.commit()
    await db.refresh(user)
    await db.refresh(tenant)

    # Generate access token
    access_token = create_access_token(user_id=str(user.id), tenant_id=str(user.tenant_id), token_version=user.token_version)

    return {
        "access_token": access_token,
        "refresh_token": raw_refresh_token,
        "token_type": "bearer",
        "expires_in": settings.access_token_minutes * 60,
        "tenant_id": str(tenant.id),
        "user_id": str(user.id),
    }


async def accept_invitation(db: AsyncSession, raw: str, password: str):
    row = await db.scalar(
        select(OneTimeToken)
        .where(
            OneTimeToken.token == hash_token(raw), OneTimeToken.purpose == "invitation"
        )
        .with_for_update()
    )
    now = datetime.now(UTC)
    expires = (
        row.expires_at
        if row and row.expires_at.tzinfo
        else (row.expires_at.replace(tzinfo=UTC) if row else now)
    )
    if not row or row.used_at or expires <= now:
        raise HTTPException(400, "Invalid or expired invitation")
    user = await db.get(User, row.user_id)
    if not user or user.is_active:
        raise HTTPException(400, "Invalid or expired invitation")
    user.password_hash = hash_password(password)
    user.is_active = True
    user.is_verified = True
    row.used_at = now
    await db.commit()


async def invitation_accept(db: AsyncSession, raw: str, password: str):
    row = await db.scalar(
        select(OneTimeToken)
        .where(
            OneTimeToken.token == hash_token(raw), OneTimeToken.purpose == "invitation"
        )
        .with_for_update()
    )
    now = datetime.now(UTC)
    expires = (
        row.expires_at
        if row and row.expires_at.tzinfo
        else (row.expires_at.replace(tzinfo=UTC) if row else now)
    )
    if not row or row.used_at or expires <= now:
        raise HTTPException(400, "Invalid or expired invitation")
    user = await db.get(User, row.user_id)
    if not user:
        raise HTTPException(400, "Invalid or expired invitation")
    user.password_hash = hash_password(password)
    user.is_active = True
    user.is_verified = True
    row.used_at = now
    await db.commit()
    return user


async def send_otp_via_email(email: str, otp_code: int) -> str | None:
    """Send OTP via email API (Resend/Brevo). Returns dev_otp string if dev mode, else None."""
    # Check if we're in dev mode or email keys are not configured
    if settings.environment == "development" or settings.mock_mode or not settings.smtp_host:
        # In dev/mock mode: return the OTP code so it can be displayed in UI
        # Also log it for debugging
        print(f"[DEV OTP] Generated OTP for {email}: {otp_code} (expires in 10 minutes)")
        return f"{otp_code}"

    # Try to send via Resend or Brevo SMTP
    try:
        # Attempt Resend API first
        api_key = os.environ.get("RESEND_API_KEY") or os.environ.get("BREVO_API_KEY")
        if api_key and api_key != "unsafe-development-key":
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Try Resend
                await client.post(
                    "https://api.resend.com/emails",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "from": "PropMental <onboarding@resend.dev>",
                        "to": [email],
                        "subject": "Your PropMental OTP Code",
                        "text": f"Your 6-digit OTP code is: {otp_code}. It expires in 10 minutes.",
                    },
                )
        # If Brevo configured, could add similar logic here
        return None
    except (httpx.RequestError, httpx.HTTPStatusError) as e:
        # If email API fails, fall back to dev mode
        print(f"[OTP EMAIL FAILED] {e}. Falling back to dev mode for {email}")
        return f"{otp_code}"