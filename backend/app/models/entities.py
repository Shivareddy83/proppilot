"""
PropMental - Real Estate Models

SQLAlchemy 2.0 async models for tenant-isolated real estate entities:
- User: System user with tenant isolation
- Project: Builder projects with RERA ID, micro-market, pricing
- Lead: Prospects with AI intent scoring, preferred languages
- CallLog: Voice/WhatsApp call transcripts
- SiteVisit: Scheduled site visits with booking status
"""

from datetime import datetime, timezone
from typing import Optional, List
import uuid

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, String, Text, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from datetime import datetime, timedelta


class RefreshSession(Base):
    """Refresh session token for authenticated users."""

    __tablename__ = "refresh_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    refresh_token_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="refresh_sessions")

    def __repr__(self) -> str:
        return f"<RefreshSession(id={self.id}, user_id={self.user_id})>"


class OneTimeToken(Base):
    """One-time use invitation/activation token."""

    __tablename__ = "one_time_tokens"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    token: Mapped[str] = mapped_column(String(255), nullable=False)
    purpose: Mapped[str] = mapped_column(String(50), nullable=False)  # invitation, password-reset, etc.
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="one_time_tokens")

    def __repr__(self) -> str:
        return f"<OneTimeToken(id={self.id}, email={self.email!r}, purpose={self.purpose!r})>"


class Tenant(Base):
    """Tenant (builder/channel partner) with isolated data."""

    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(
        String(80), nullable=False, unique=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="tenant", cascade="all, delete-orphan"
    )
    projects: Mapped[list["Project"]] = relationship(
        "Project", back_populates="tenant", cascade="all, delete-orphan"
    )
    leads: Mapped[list["Lead"]] = relationship(
        "Lead", back_populates="tenant", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="tenant", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Tenant(id={self.id}, name={self.name!r}, slug={self.slug!r})>"


class Permission(Base):
    """Permission code for granular access control."""

    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    code: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    def __repr__(self) -> str:
        return f"<Permission(id={self.id}, code={self.code!r})>"


class Role(Base):
    """Role with permission codes for access control."""

    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    permissions: Mapped[List[str]] = mapped_column(
        JSON, nullable=False, default=list
    )

    __table_args__ = (
        UniqueConstraint("name", "tenant_id", name="uq_role_name_tenant"),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="roles")

    def __repr__(self) -> str:
        return f"<Role(id={self.id}, name={self.name!r})>"


class User(Base):
    """
    System user - authenticated tenant representative.

    Tenant-isolated: Each user belongs to exactly one tenant.
    """

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True, index=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    roles: Mapped[list["Role"]] = relationship(
        "Role", back_populates="user", cascade="all, delete-orphan"
    )
    refresh_sessions: Mapped[list["RefreshSession"]] = relationship(
        "RefreshSession", back_populates="user", cascade="all, delete-orphan"
    )
    one_time_tokens: Mapped[list["OneTimeToken"]] = relationship(
        "OneTimeToken", back_populates="user", cascade="all, delete-orphan"
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="users")
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="actor", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, name={repr(self.name)}, email={repr(self.email)})>"


class Project(Base):
    """
    Real estate project - builder's property development.

    Tenant-isolated: Each project belongs to exactly one tenant (builder/channel partner).
    """

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    rera_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)
    micro_market: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True
    )
    bhk_configs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    starting_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    brochure_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    maps_pin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    leads: Mapped[list["Lead"]] = relationship(
        "Lead", back_populates="project", cascade="all, delete-orphan"
    )
    site_visits: Mapped[list["SiteVisit"]] = relationship(
        "SiteVisit", back_populates="project", cascade="all, delete-orphan"
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="projects")

    __table_args__ = (
        Index("ix_projects_tenant_id_name", "tenant_id", "name"),
        Index("ix_projects_tenant_id_micro_market", "tenant_id", "micro_market"),
    )

    def __repr__(self) -> str:
        return f"<Project(id={self.id}, name={self.name!r}, rera_id={self.rera_id!r})>"


class Lead(Base):
    """
    Real estate lead - prospect with contact info and engagement status.

    Tenant-isolated: Each lead belongs to exactly one tenant.
    AI intent scoring tracks hot leads for sub-15-second speed-to-lead.
    """

    __tablename__ = "leads"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    source: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # Meta Ads, 99acres, MagicBricks, Website
    budget: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    preferred_language: Mapped[str] = mapped_column(
        String(10), nullable=False, default="en-IN"
    )  # te-IN, hi-IN, en-IN
    ai_intent_score: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, index=True
    )  # 0-100, hot leads >= 75
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="New", index=True
    )  # New, Contacted, Qualified, SiteVisitBooked, Closed
    first_contacted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    project: Mapped[Optional["Project"]] = relationship("Project", back_populates="leads")
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="leads")
    call_logs: Mapped[list["CallLog"]] = relationship(
        "CallLog", back_populates="lead", cascade="all, delete-orphan"
    )
    site_visits: Mapped[list["SiteVisit"]] = relationship(
        "SiteVisit", back_populates="lead", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_leads_tenant_id_status", "tenant_id", "status"),
        Index("ix_leads_tenant_id_ai_intent_score", "tenant_id", "ai_intent_score"),
        Index("ix_leads_tenant_id_first_contacted_at", "tenant_id", "first_contacted_at"),
        Index("ix_leads_tenant_id_phone", "tenant_id", "phone"),
        Index("ix_leads_tenant_id_email", "tenant_id", "email"),
    )

    def __repr__(self) -> str:
        return f"<Lead(id={self.id}, name={self.name!r}, phone={self.phone!r}, intent={self.ai_intent_score})>"


class CallLog(Base):
    """
    Call log - recorded voice or WhatsApp conversation.

    Tenant-isolated: Each call log belongs to exactly one tenant.
    """

    __tablename__ = "call_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # Voice, WhatsApp
    language_used: Mapped[str] = mapped_column(
        String(10), nullable=False
    )  # te-IN, hi-IN, en-IN
    transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recording_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    lead: Mapped["Lead"] = relationship("Lead", back_populates="call_logs")

    __table_args__ = (
        Index("ix_call_logs_tenant_id_lead_id", "tenant_id", "lead_id"),
        Index("ix_call_logs_tenant_id_channel", "tenant_id", "channel"),
    )

    def __repr__(self) -> str:
        return f"<CallLog(id={self.id}, lead_id={self.lead_id}, channel={self.channel})>"


class SiteVisit(Base):
    """
    Site visit - scheduled property tour.

    Tenant-isolated: Each site visit belongs to exactly one tenant.
    """

    __tablename__ = "site_visits"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    assigned_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    pickup_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Scheduled", index=True
    )  # Scheduled, Completed, NoShow
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    lead: Mapped["Lead"] = relationship("Lead", back_populates="site_visits")
    project: Mapped["Project"] = relationship("Project", back_populates="site_visits")

    __table_args__ = (
        Index("ix_site_visits_tenant_id_status", "tenant_id", "status"),
        Index("ix_site_visits_tenant_id_scheduled_at", "tenant_id", "scheduled_at"),
        Index("ix_site_visits_tenant_id_lead_id", "tenant_id", "lead_id"),
        Index("ix_site_visits_tenant_id_project_id", "tenant_id", "project_id"),
    )

    def __repr__(self) -> str:
        return f"<SiteVisit(id={self.id}, status={self.status}, scheduled_at={self.scheduled_at})>"


class AuditLog(Base):
    """Audit log for tracking actions across tenants."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    request_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="audit_logs")
    actor: Mapped["User"] = relationship("User", back_populates="audit_logs")

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action!r}, tenant_id={self.tenant_id!r})>"