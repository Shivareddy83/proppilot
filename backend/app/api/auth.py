from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.session import get_db
from app.schemas.auth import (
    InvitationAccept,
    LoginIn,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshIn,
    RegisterIn,
    TokenOut,
    UserOut,
)
from app.services.auth import (
    accept_invitation,
    confirm_password_reset,
    login,
    register,
    request_password_reset,
    revoke_refresh,
    rotate_refresh,
    token_pair,
)

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=TokenOut, status_code=201)
async def register_route(data: RegisterIn, request: Request, db: AsyncSession = Depends(get_db)):
    request_id = getattr(request.state, "request_id", None)
    user, _tenant, refresh = await register(db, data, request_id)
    return token_pair(user, refresh)


@router.post("/login", response_model=TokenOut)
async def login_route(data: LoginIn, db: AsyncSession = Depends(get_db)):
    user, refresh, _otp_code, dev_otp = await login(db, data.email, data.password, data.tenant_slug)
    response = token_pair(user, refresh)
    # Include dev_otp in response when available (dev mode or email not configured)
    if dev_otp:
        response["dev_otp"] = dev_otp
    return response


@router.post("/refresh", response_model=TokenOut)
async def refresh_route(data: RefreshIn, db: AsyncSession = Depends(get_db)):
    user, raw = await rotate_refresh(db, data.refresh_token)
    return token_pair(user, raw)


@router.post("/logout", status_code=204)
async def logout_route(data: RefreshIn, db: AsyncSession = Depends(get_db)):
    await revoke_refresh(db, data.refresh_token)


@router.post("/password-reset-request")
async def reset_request(data: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    token = await request_password_reset(db, data.email, data.tenant_slug)
    result = {"message": "If the account exists, reset instructions will be sent."}
    if token:
        result["mock_reset_token"] = token
    return result


@router.post("/password-reset-confirm")
async def reset_confirm(data: PasswordResetConfirm, db: AsyncSession = Depends(get_db)):
    await confirm_password_reset(db, data.token, data.new_password)
    return {"message": "Password updated"}


@router.post("/invitation-accept")
async def invitation_accept(data: InvitationAccept, db: AsyncSession = Depends(get_db)):
    await accept_invitation(db, data.token, data.password)
    return {"message": "Invitation accepted"}


@router.get("/me", response_model=UserOut)
async def auth_me(user=Depends(current_user)):
    """Get current authenticated user info including tenant_id."""
    return UserOut(
        id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        name=user.name,
        is_active=user.is_active,
    )
