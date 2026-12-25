"""
PropMental - Real Estate REST API

REST CRUD endpoints for:
- /projects (CRUD)
- /leads (CRUD)
- /site-visits (CRUD)
- /analytics/speed-to-lead (analytics)

All endpoints enforce strict tenant_id isolation via `current_user` dependency
from `app.api.deps` which validates JWT and extracts `user.tenant_id`.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Dict

from app.db.session import get_async_session, get_db
from app.utils.model import to_dict
from app.api.deps import get_current_user
from app.models.entities import Project, Lead, CallLog, SiteVisit
from app.repositories.real_estate import (
    ProjectRepository,
    LeadRepository,
    CallLogRepository,
    SiteVisitRepository,
)
from app.schemas.real_estate import (
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    LeadCreate,
    LeadRead,
    LeadUpdate,
    CallLogCreate,
    CallLogRead,
    SiteVisitCreate,
    SiteVisitRead,
    SiteVisitStatusUpdate,
    SpeedToLeadAnalytics,
)


router = APIRouter(prefix="/v1", tags=["real-estate"])


# Initialize repositories
project_repo = ProjectRepository()
lead_repo = LeadRepository()
call_log_repo = CallLogRepository()
site_visit_repo = SiteVisitRepository()

# Onboarding router prefix
onboard_router = APIRouter(prefix="/onboard", tags=["onboarding"])


@onboard_router.post("/tenant", response_model=None, status_code=201)
async def create_onboarded_tenant(
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """1-click multi-tenant client onboarding.

    Creates a new tenant with owner role and permissions in a single call.
    The authenticated user must be an owner of an existing tenant.

    Request body:
    - tenant_name: Human-readable tenant name
    - tenant_slug: Unique slug (e.g., 'acme-realty')
    - email: Owner's email address
    - password: Owner's password (min 12 chars)

    Returns auth credentials for the new tenant's owner.
    """
    from app.services.auth import onboard_tenant

    # Only owners can onboard sub-tenants
    owner_permission = any(
        permission.code == "users:write"
        for role in current_user.roles
        for permission in role.permissions
    )
    if not owner_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only tenant owners can onboard new tenants",
        )

    result = await onboard_tenant(
        db=session,
        email=payload.email,
        password=payload.password,
        tenant_slug=payload.tenant_slug,
        tenant_name=payload.tenant_name,
    )
    return result


# Include onboard routes in main router
router.include_router(onboard_router)


# -----------------------
# Project Endpoints
# -----------------------

@router.post("/projects", response_model=None, status_code=201)
async def create_project(
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Create a new project for the authenticated tenant."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    if hasattr(payload, 'model_dump'):
        payload_dict = payload.model_dump(exclude_unset=True)
    else:
        payload_dict = dict(payload)
    project = Project(
        **payload_dict,
        tenant_id=tenant_id,
    )
    session.add(project)
    await session.commit()
    await session.refresh(project)
    if hasattr(payload, 'model_dump'):
        return {"id": str(project.id), "tenant_id": str(project.tenant_id), **payload.model_dump(exclude_unset=True)}
    else:
        return {"id": str(project.id), "tenant_id": str(project.tenant_id), **payload_dict}


@router.get("/projects", response_model=None)
async def list_projects(
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List all projects for the authenticated tenant."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    projects = await project_repo.get_by_tenant(session, tenant_id=tenant_id)
    return [
        {"id": str(p.id), "tenant_id": str(p.tenant_id), **{k: v for k, v in to_dict(p).items() if k != "id"}}
        for p in projects
    ]


@router.get("/projects/{project_id}", response_model=None)
async def get_project(
    project_id: str,
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a single project by ID with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    project = await project_repo.get_by_id(session, id=project_id, tenant_id=tenant_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied",
        )
    return {"id": str(project.id), "tenant_id": str(project.tenant_id), **{k: v for k, v in to_dict(project).items() if k != "id"}}


@router.patch("/projects/{project_id}", response_model=None)
async def update_project(
    project_id: str,
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Update a project with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    project = await project_repo.get_by_id(session, id=project_id, tenant_id=tenant_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied",
        )
    if hasattr(payload, 'model_dump'):
        update_data = payload.model_dump(exclude_unset=True, exclude_none=True)
    else:
        update_data = {k: v for k, v in dict(payload).items() if v is not None}
    for field, value in update_data.items():
        setattr(project, field, value)
    await session.commit()
    await session.refresh(project)
    return {"id": str(project.id), "tenant_id": str(project.tenant_id), **{k: v for k, v in to_dict(project).items() if k != "id"}}


@router.delete("/projects/{project_id}", response_model=None, status_code=204)
async def delete_project(
    project_id: str,
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Delete a project with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    project = await project_repo.get_by_id(session, id=project_id, tenant_id=tenant_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied",
        )
    await session.delete(project)
    await session.commit()
    return None


# -----------------------
# Lead Endpoints
# -----------------------

@router.post("/leads", response_model=None, status_code=201)
async def create_lead(
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Create a new lead for the authenticated tenant."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    if hasattr(payload, 'model_dump'):
        payload_dict = payload.model_dump(exclude_unset=True)
    else:
        payload_dict = dict(payload)
    lead = Lead(
        **payload_dict,
        tenant_id=tenant_id,
    )
    session.add(lead)
    await session.commit()
    await session.refresh(lead)
    if hasattr(payload, 'model_dump'):
        return {"id": str(lead.id), "tenant_id": str(lead.tenant_id), "project_id": None, **payload.model_dump(exclude_unset=True)}
    else:
        return {"id": str(lead.id), "tenant_id": str(lead.tenant_id), "project_id": None, **payload_dict}


@router.get("/leads", response_model=None)
async def list_leads(
    session=Depends(get_db),
    current_user=Depends(get_current_user),
    status_filter=None,
    source_filter=None,
):
    """List all leads for the authenticated tenant."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    leads = await lead_repo.get_by_tenant(session, tenant_id=tenant_id)
    result = [
        {"id": str(l.id), "tenant_id": str(l.tenant_id), **{k: v for k, v in to_dict(l).items() if k != "id"}}
        for l in leads
    ]
    if status_filter:
        result = [l for l in result if l.get("status") == status_filter]
    if source_filter:
        result = [l for l in result if l.get("source") == source_filter]
    return result


@router.get("/leads/{lead_id}", response_model=None)
async def get_lead(
    lead_id: str,
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a single lead by ID with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    lead = await lead_repo.get_by_id(session, id=lead_id, tenant_id=tenant_id)
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found or access denied",
        )
    return {"id": str(lead.id), "tenant_id": str(lead.tenant_id), **{k: v for k, v in to_dict(lead).items() if k != "id"}}


@router.patch("/leads/{lead_id}", response_model=None)
async def update_lead(
    lead_id: str,
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Update a lead with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    lead = await lead_repo.get_by_id(session, id=lead_id, tenant_id=tenant_id)
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found or access denied",
        )
    if hasattr(payload, 'model_dump'):
        update_data = payload.model_dump(exclude_unset=True, exclude_none=True)
    else:
        update_data = {k: v for k, v in dict(payload).items() if v is not None}
    for field, value in update_data.items():
        setattr(lead, field, value)
    await session.commit()
    await session.refresh(lead)
    return {"id": str(lead.id), "tenant_id": str(lead.tenant_id), **{k: v for k, v in to_dict(lead).items() if k != "id"}}


@router.delete("/leads/{lead_id}", response_model=None, status_code=204)
async def delete_lead(
    lead_id: str,
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Delete a lead with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    lead = await lead_repo.get_by_id(session, id=lead_id, tenant_id=tenant_id)
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found or access denied",
        )
    await session.delete(lead)
    await session.commit()
    return None


# -----------------------
# SiteVisit Endpoints
# -----------------------

@router.post("/site-visits", response_model=None, status_code=201)
async def create_site_visit(
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Create a new site visit for the authenticated tenant."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    # Convert payload to dict if it's a Pydantic model
    if hasattr(payload, 'model_dump'):
        payload_dict = payload.model_dump(exclude_unset=True)
    else:
        payload_dict = dict(payload)
    # Validate project and lead belong to tenant
    project = await project_repo.get_by_id(session, id=payload_dict.get("project_id"), tenant_id=tenant_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied",
        )

    lead = await lead_repo.get_by_id(session, id=payload_dict.get("lead_id"), tenant_id=tenant_id)
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found or access denied",
        )

    # Parse ISO datetime strings to Python datetime objects (SQLite requirement)
    if 'scheduled_at' in payload_dict and isinstance(payload_dict.get('scheduled_at'), str):
        payload_dict['scheduled_at'] = datetime.fromisoformat(payload_dict['scheduled_at'])

    site_visit = SiteVisit(
        **payload_dict,
        tenant_id=tenant_id,
    )
    session.add(site_visit)
    await session.commit()
    await session.refresh(site_visit)
    # Convert datetime back to ISO string for JSON serialization in the response
    result = {k: v for k, v in to_dict(site_visit).items() if k != "id"}
    if hasattr(site_visit, 'scheduled_at') and site_visit.scheduled_at is not None:
        result['scheduled_at'] = site_visit.scheduled_at.isoformat()
    return {"id": str(site_visit.id), "tenant_id": str(site_visit.tenant_id), **result}


@router.get("/site-visits", response_model=None)
async def list_site_visits(
    session=Depends(get_db),
    current_user=Depends(get_current_user),
    status_filter=None,
):
    """List all site visits for the authenticated tenant."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    visits = await site_visit_repo.get_by_tenant(session, tenant_id=tenant_id)
    result = []
    for v in visits:
        visit_dict = {k: v for k, v in to_dict(v).items() if k != "id"}
        if hasattr(v, 'scheduled_at') and v.scheduled_at is not None:
            visit_dict['scheduled_at'] = v.scheduled_at.isoformat()
        result.append({"id": str(v.id), "tenant_id": str(v.tenant_id), **visit_dict})
    if status_filter:
        result = [v for v in result if v.get("status") == status_filter]
    return result


@router.get("/site-visits/{visit_id}", response_model=None)
async def get_site_visit(
    visit_id: str,
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a single site visit by ID with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    visit = await site_visit_repo.get_by_id(session, id=visit_id, tenant_id=tenant_id)
    if not visit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site visit not found or access denied",
        )
    result = {k: v for k, v in to_dict(visit).items() if k != "id"}
    if hasattr(visit, 'scheduled_at') and visit.scheduled_at is not None:
        result['scheduled_at'] = visit.scheduled_at.isoformat()
    return {"id": str(visit.id), "tenant_id": str(visit.tenant_id), **result}


@router.patch("/site-visits/{visit_id}", response_model=None)
async def update_site_visit(
    visit_id: str,
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Update a site visit with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    visit = await site_visit_repo.get_by_id(session, id=visit_id, tenant_id=tenant_id)
    if not visit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site visit not found or access denied",
        )
    if payload:
        for field, value in payload.items():
            if hasattr(visit, field) and value is not None:
                setattr(visit, field, value)
    await session.commit()
    await session.refresh(visit)
    result = {k: v for k, v in to_dict(visit).items() if k != "id"}
    if hasattr(visit, 'scheduled_at') and visit.scheduled_at is not None:
        result['scheduled_at'] = visit.scheduled_at.isoformat()
    return {"id": str(visit.id), "tenant_id": str(visit.tenant_id), **result}


@router.patch("/site-visits/{visit_id}/status", response_model=None)
async def update_site_visit_status(
    visit_id: str,
    payload=Body(...),
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Update only the status of a site visit."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    visit = await site_visit_repo.get_by_id(session, id=visit_id, tenant_id=tenant_id)
    if not visit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site visit not found or access denied",
        )
    visit.status = payload.get('status') if isinstance(payload, dict) else payload.status
    await session.commit()
    await session.refresh(visit)
    result = {k: v for k, v in to_dict(visit).items() if k != "id"}
    if hasattr(visit, 'scheduled_at') and visit.scheduled_at is not None:
        result['scheduled_at'] = visit.scheduled_at.isoformat()
    return {"id": str(visit.id), "tenant_id": str(visit.tenant_id), **result}


@router.delete("/site-visits/{visit_id}", response_model=None, status_code=204)
async def delete_site_visit(
    visit_id: str,
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Delete a site visit with tenant scoping."""
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    visit = await site_visit_repo.get_by_id(session, id=visit_id, tenant_id=tenant_id)
    if not visit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Site visit not found or access denied",
        )
    await session.delete(visit)
    await session.commit()
    return None


# -----------------------
# Analytics Endpoint
# -----------------------

@router.get("/analytics/speed-to-lead", response_model=None)
async def speed_to_lead_analytics(
    session=Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Calculate speed-to-lead analytics for the authenticated tenant.

    Returns average seconds between lead created_at and first_contacted_at,
    total leads, hot leads >= 75, and booked site visits.
    """
    from sqlalchemy import func

    # Total leads
    tenant_id = current_user.tenant_id if hasattr(current_user, 'tenant_id') else str(current_user.get("tenant_id"))
    total_count_stmt = select(func.count(Lead.id)).where(Lead.tenant_id == tenant_id)
    total_result = await session.execute(total_count_stmt)
    total_leads = total_result.scalar_one()

    # Hot leads (AI intent score >= 75)
    hot_count_stmt = select(func.count(Lead.id)).where(
        Lead.tenant_id == tenant_id,
        Lead.ai_intent_score >= 75,
    )
    hot_result = await session.execute(hot_count_stmt)
    hot_leads = hot_result.scalar_one()

    # Average speed-to-lead (seconds from created_at to first_contacted_at)
    avg_stmt = select(func.avg(
        func.extract("epoch", Lead.first_contacted_at - Lead.created_at)
    )).where(
        Lead.tenant_id == tenant_id,
        Lead.first_contacted_at.isnot(None),
    )
    avg_result = await session.execute(avg_stmt)
    average_seconds = float(avg_result.scalar_one()) if avg_result.scalar() else 0.0

    # Booked site visits
    booked_stmt = select(func.count()).select_from(SiteVisit).where(
        SiteVisit.tenant_id == tenant_id,
        SiteVisit.status == "SiteVisitBooked",
    )
    booked_result = await session.execute(booked_stmt)
    booked_site_visits = booked_result.scalar_one()

    # Hot to booked ratio
    if booked_site_visits > 0:
        hot_to_booked_ratio = round(hot_leads / booked_site_visits, 2)
    else:
        hot_to_booked_ratio = round(hot_leads / max(total_leads, 1), 2) if total_leads > 0 else 0.0

    return {
        "average_seconds": round(average_seconds, 2),
        "total_leads": total_leads,
        "hot_leads": hot_leads,
        "booked_site_visits": booked_site_visits,
        "hot_to_booked_ratio": hot_to_booked_ratio,
    }