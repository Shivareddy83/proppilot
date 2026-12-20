"""
PropMental - Pydantic Schemas

Real estate schemas for Project, Lead, CallLog, and SiteVisit.
All schemas enforce tenant_id isolation and support CRUD operations.
"""

from enum import Enum
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import Field, validator
from pydantic.types import PositiveInt

from app.schemas.base import BaseRead, BaseCreate, BaseUpdate


# region Enums

class LeadSource(str, Enum):
    """Lead source enumeration."""

    Meta_Ads = "Meta Ads"
    NinetyNineAcres = "99acres"
    MagicBricks = "MagicBricks"
    Website = "Website"


class LeadStatus(str, Enum):
    """Lead status enumeration."""

    New = "New"
    Contacted = "Contacted"
    Qualified = "Qualified"
    SiteVisitBooked = "SiteVisitBooked"
    Closed = "Closed"


class CallChannel(str, Enum):
    """Call channel enumeration."""

    Voice = "Voice"
    WhatsApp = "WhatsApp"


class VisitStatus(str, Enum):
    """Site visit status enumeration."""

    Scheduled = "Scheduled"
    Completed = "Completed"
    NoShow = "NoShow"


class PreferredLanguage(str, Enum):
    """Preferred language enumeration for Telugu, Hindi, English."""

    te_IN = "te-IN"
    hi_IN = "hi-IN"
    en_IN = "en-IN"

# endregion


# region Project Schemas

class ProjectCreate(BaseCreate):
    """Schema for creating a new project."""

    name: str = Field(..., min_length=1, max_length=255, description="Project name")
    rera_id: Optional[str] = Field(
        None, max_length=50, description="RERA registration ID (unique)"
    )
    micro_market: Optional[str] = Field(
        None, max_length=100, description="Micro-market area (e.g. Kokapet, Tellapur, Gachibowli)"
    )
    bhk_configs: Optional[str] = Field(
        None, description="BHK configurations (e.g. 2BHK, 3BHK, 4BHK)"
    )
    starting_price: Optional[PositiveInt] = Field(
        None, description="Starting price in INR (crores or lakhs)"
    )
    brochure_url: Optional[str] = Field(
        None, max_length=500, description="URL to project brochure"
    )
    maps_pin_url: Optional[str] = Field(
        None, max_length=500, description="Google Maps pin URL"
    )

    @validator("name")
    def name_not_empty(cls, v):
        if not v.strip():
            raise ValueError("Project name cannot be empty")
        return v


class ProjectRead(BaseRead):
    """Schema for reading project data."""

    id: UUID
    tenant_id: UUID
    name: str
    rera_id: Optional[str] = None
    micro_market: Optional[str] = None
    bhk_configs: Optional[str] = None
    starting_price: Optional[PositiveInt] = None
    brochure_url: Optional[str] = None
    maps_pin_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @validator("id", pre=True)
    def parse_id(cls, v):
        if isinstance(v, str):
            return UUID(v)
        return v


class ProjectUpdate(BaseUpdate):
    """Schema for updating a project."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    rera_id: Optional[str] = Field(None, max_length=50)
    micro_market: Optional[str] = Field(None, max_length=100)
    bhk_configs: Optional[str] = Field(None)
    starting_price: Optional[PositiveInt] = Field(None)
    brochure_url: Optional[str] = Field(None, max_length=500)
    maps_pin_url: Optional[str] = Field(None, max_length=500)

    @validator("name")
    def name_not_empty_if_provided(cls, v):
        if v is not None and not v.strip():
            raise ValueError("Project name cannot be empty")
        return v

# endregion


# region Lead Schemas

class LeadCreate(BaseCreate):
    """Schema for creating a new lead."""

    name: str = Field(..., min_length=1, max_length=255, description="Lead full name")
    phone: str = Field(..., min_length=5, max_length=20, description="Lead phone number")
    email: Optional[str] = Field(
        None, max_length=255, description="Lead email address"
    )
    source: LeadSource = Field(
        ..., description="Lead source (Meta Ads, 99acres, MagicBricks, Website)"
    )
    budget: Optional[PositiveInt] = Field(
        None, description="Lead budget in INR"
    )
    preferred_language: PreferredLanguage = Field(
        ..., description="Preferred language (te-IN, hi-IN, en-IN)"
    )

    @validator("phone")
    def phone_valid_format(cls, v):
        if not v.strip():
            raise ValueError("Phone number cannot be empty")
        return v


class LeadRead(BaseRead):
    """Schema for reading lead data."""

    id: UUID
    tenant_id: UUID
    project_id: Optional[UUID]
    name: str
    phone: str
    email: Optional[str] = None
    source: LeadSource
    budget: Optional[PositiveInt] = None
    preferred_language: PreferredLanguage
    ai_intent_score: int = 0
    status: LeadStatus
    first_contacted_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @validator("id", pre=True)
    def parse_id(cls, v):
        if isinstance(v, str):
            return UUID(v)
        return v


class LeadUpdate(BaseUpdate):
    """Schema for updating a lead."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[str] = Field(None, max_length=255)
    budget: Optional[PositiveInt] = Field(None)
    preferred_language: Optional[PreferredLanguage] = Field(None)
    status: Optional[LeadStatus] = Field(None)
    ai_intent_score: Optional[int] = Field(None, ge=0, le=100)

# endregion


# region CallLog Schemas

class CallLogCreate(BaseCreate):
    """Schema for creating a new call log."""

    lead_id: UUID = Field(..., description="FK to Lead")
    channel: CallChannel = Field(..., description="Voice or WhatsApp")
    language_used: PreferredLanguage = Field(
        ..., description="Language used (te-IN, hi-IN, en-IN)"
    )
    transcript: Optional[str] = Field(None, description="Full transcript")
    summary: Optional[str] = Field(None, description="Call summary")


class CallLogRead(BaseRead):
    """Schema for reading call log data."""

    id: UUID
    tenant_id: UUID
    lead_id: UUID
    channel: CallChannel
    language_used: PreferredLanguage
    transcript: Optional[str] = None
    summary: Optional[str] = None
    recording_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @validator("id", pre=True)
    def parse_id(cls, v):
        if isinstance(v, str):
            return UUID(v)
        return v


class CallLogUpdate(BaseUpdate):
    """Schema for updating a call log."""

    transcript: Optional[str] = Field(None)
    summary: Optional[str] = Field(None)
    recording_url: Optional[str] = Field(None, max_length=500)

# endregion


# region SiteVisit Schemas

class SiteVisitCreate(BaseCreate):
    """Schema for creating a new site visit."""

    lead_id: UUID = Field(..., description="FK to Lead")
    project_id: UUID = Field(..., description="FK to Project")
    scheduled_at: datetime = Field(..., description="Scheduled date/time")
    assigned_user_id: Optional[UUID] = Field(
        None, description="FK to user assigned to the visit"
    )
    pickup_required: bool = Field(
        False, description="Whether pickup/drop required"
    )


class SiteVisitStatusUpdate(BaseUpdate):
    """Schema for updating site visit status only."""

    status: VisitStatus = Field(
        ..., description="Status: Scheduled, Completed, or NoShow"
    )


class SiteVisitRead(BaseRead):
    """Schema for reading site visit data."""

    id: UUID
    tenant_id: UUID
    lead_id: UUID
    project_id: UUID
    scheduled_at: datetime
    assigned_user_id: Optional[UUID] = None
    pickup_required: bool
    status: VisitStatus
    created_at: datetime

    model_config = {"from_attributes": True}

    @validator("id", pre=True)
    def parse_id(cls, v):
        if isinstance(v, str):
            return UUID(v)
        return v


class SiteVisitUpdate(BaseUpdate):
    """Schema for updating a site visit."""

    assigned_user_id: Optional[UUID] = Field(None)
    pickup_required: Optional[bool] = Field(None)
    status: Optional[VisitStatus] = Field(None)

# endregion


# region Analytics Schemas

class SpeedToLeadAnalytics(BaseRead):
    """Schema for speed-to-lead analytics."""

    average_seconds: float = Field(..., description="Average seconds from created_at to first_contacted_at")
    total_leads: int = Field(..., description="Total number of leads")
    hot_leads: int = Field(..., description="Number of leads with AI intent score >= 75")
    booked_site_visits: int = Field(
        ..., description="Number of site visits with status SiteVisitBooked"
    )
    hot_to_booked_ratio: float = Field(
        ..., description="Ratio of hot leads to booked site visits"
    )

# endregion