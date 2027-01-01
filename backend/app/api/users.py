from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.core.config import settings
from app.core.security import hash_password, hash_token, new_opaque_token
from app.db.session import get_db
from app.models.entities import OneTimeToken, Role, User
from app.repositories.base import UserRepository
from app.schemas.auth import AssignRoleIn, InviteIn, UserOut, UserPatch
from app.services.audit import audit

router=APIRouter(prefix="/users",tags=["users"])
@router.post("",status_code=201)
async def create_user(data:InviteIn,request:Request,user=Depends(require_permission("users:write")),db:AsyncSession=Depends(get_db)):
    exists=await db.scalar(select(User).where(User.tenant_id==user.tenant_id,User.email==data.email.lower()))
    if exists: raise HTTPException(409,"User already exists")
    # Invitation acceptance is represented by an inactive account with a random unusable credential.
    import secrets
    obj=User(tenant_id=user.tenant_id,email=data.email.lower(),name=data.full_name,password_hash=hash_password(secrets.token_urlsafe(32)),is_active=False)
    db.add(obj); await db.flush()
    invite_token=new_opaque_token()
    db.add(OneTimeToken(tenant_id=user.tenant_id,user_id=obj.id,email=data.email.lower(),purpose="invitation",token=hash_token(invite_token),expires_at=datetime.now(UTC)+timedelta(hours=settings.invitation_hours)))
    request_id=getattr(request.state, "request_id", None)
    await audit(db,user.tenant_id,user.id,"user.invited","user",obj.id,request_id); await db.commit(); await db.refresh(obj)
    result=UserOut.model_validate(obj).model_dump(mode="json")
    if settings.mock_mode: result["mock_invitation_token"]=invite_token
    return result
@router.get("",response_model=list[UserOut])
async def list_users(offset:int=0,limit:int=100,user=Depends(require_permission("users:read")),db:AsyncSession=Depends(get_db)):
    return await UserRepository(db,user.tenant_id).list(offset,limit)
@router.get("/{user_id}",response_model=UserOut)
async def get_user(user_id:UUID,user=Depends(require_permission("users:read")),db:AsyncSession=Depends(get_db)):
    obj=await UserRepository(db,user.tenant_id).get(user_id)
    if not obj: raise HTTPException(404,"User not found")
    return obj
@router.patch("/{user_id}",response_model=UserOut)
async def patch_user(user_id:UUID,data:UserPatch,request:Request,user=Depends(require_permission("users:write")),db:AsyncSession=Depends(get_db)):
    obj=await UserRepository(db,user.tenant_id).get(user_id)
    if not obj: raise HTTPException(404,"User not found")
    changes=data.model_dump(exclude_unset=True)
    if obj.id==user.id and changes.get("is_active") is False: raise HTTPException(400,"Cannot deactivate your own account")
    for key,value in changes.items(): setattr(obj,key,value)
    await audit(db,user.tenant_id,user.id,"user.updated","user",obj.id,request.state.request_id,{"fields":list(changes)})
    await db.commit(); await db.refresh(obj); return obj
@router.delete("/{user_id}",status_code=204)
async def delete_user(user_id:UUID,request:Request,user=Depends(require_permission("users:write")),db:AsyncSession=Depends(get_db)):
    obj=await UserRepository(db,user.tenant_id).get(user_id)
    if not obj: raise HTTPException(404,"User not found")
    if obj.id==user.id: raise HTTPException(400,"Cannot delete your own account")
    obj.is_active=False; obj.token_version+=1; await audit(db,user.tenant_id,user.id,"user.deactivated","user",obj.id,request.state.request_id); await db.commit()
@router.post("/{user_id}/roles",status_code=204)
async def assign_role(user_id:UUID,data:AssignRoleIn,request:Request,user=Depends(require_permission("roles:write")),db:AsyncSession=Depends(get_db)):
    obj=await UserRepository(db,user.tenant_id).get(user_id)
    role=await db.scalar(select(Role).where(Role.id==UUID(data.role_id),Role.tenant_id==user.tenant_id))
    if not obj or not role: raise HTTPException(404,"User or role not found")
    if role.is_system and not any(r.name=="Owner" for r in user.roles): raise HTTPException(403,"Cannot assign system role")
    if role not in obj.roles: obj.roles.append(role)
    await audit(db,user.tenant_id,user.id,"user.role_assigned","user",obj.id,request.state.request_id,{"role_id":str(role.id)}); await db.commit()
