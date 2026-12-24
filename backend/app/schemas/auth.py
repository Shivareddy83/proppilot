from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, ConfigDict
class RegisterIn(BaseModel):
    tenant_name: str = Field(min_length=2, max_length=180)
    tenant_slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    full_name: str = Field(min_length=2, max_length=180)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    tenant_slug: str = Field(min_length=2, max_length=80)
class RefreshIn(BaseModel): refresh_token: str = Field(min_length=32, max_length=256)
class TokenOut(BaseModel): access_token: str; refresh_token: str; token_type: str = "bearer"; expires_in: int; dev_otp: str | None = None
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID; tenant_id: UUID; email: EmailStr; full_name: str; is_active: bool
class TenantCreate(BaseModel): name: str = Field(min_length=2, max_length=180); slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
class TenantOut(BaseModel): id: UUID; name: str; slug: str
class PasswordResetRequest(BaseModel): email: EmailStr; tenant_slug: str
class PasswordResetConfirm(BaseModel): token: str = Field(min_length=32); new_password: str = Field(min_length=12, max_length=128)
class InviteIn(BaseModel): email: EmailStr; full_name: str = Field(min_length=2, max_length=180)
class RoleCreate(BaseModel): name: str = Field(min_length=2, max_length=80); description: str|None = Field(default=None, max_length=255); permission_codes: list[str] = []
class AssignRoleIn(BaseModel): role_id: str
class UserPatch(BaseModel): full_name: str|None = Field(default=None, min_length=2, max_length=180); is_active: bool|None = None

class InvitationAccept(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    password: str = Field(min_length=12, max_length=128)
