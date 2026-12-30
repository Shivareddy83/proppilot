"""real_estate_models

Revision ID: 0002
Revises: 0001_initial
Create Date: 2026-12-20

PropMental real estate models:
- Project: builder projects with RERA ID, micro-market, pricing
- Lead: prospects with AI intent scoring, preferred languages
- CallLog: voice/WhatsApp call transcripts
- SiteVisit: scheduled site visits with booking status
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "0002"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 0001_initial runs create_all on the current models, so a fresh database
    # already has these tables.
    if sa.inspect(op.get_bind()).has_table("projects"):
        return

    # Create projects table
    op.create_table(
        "projects",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("rera_id", sa.String(length=50), nullable=True),
        sa.Column("micro_market", sa.String(length=100), nullable=True),
        sa.Column("bhk_configs", sa.Text(), nullable=True),
        sa.Column("starting_price", sa.Integer(), nullable=True),
        sa.Column("brochure_url", sa.String(length=500), nullable=True),
        sa.Column("maps_pin_url", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at", postgresql.TIMESTAMP(timezone=True), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenants.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rera_id"),
    )
    op.create_index(
        op.f("ix_projects_id"), "projects", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_projects_tenant_id"), "projects", ["tenant_id"], unique=False
    )
    op.create_index(
        op.f("ix_projects_tenant_id_name"),
        "projects",
        ["tenant_id", "name"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_tenant_id_micro_market"),
        "projects",
        ["tenant_id", "micro_market"],
        unique=False,
    )

    # Create leads table
    op.create_table(
        "leads",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("budget", sa.Integer(), nullable=True),
        sa.Column("preferred_language", sa.String(length=10), nullable=False),
        sa.Column("ai_intent_score", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column(
            "first_contacted_at", postgresql.TIMESTAMP(timezone=True), nullable=True
        ),
        sa.Column(
            "created_at", postgresql.TIMESTAMP(timezone=True), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenants.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_leads_id"), "leads", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_leads_tenant_id"), "leads", ["tenant_id"], unique=False
    )
    op.create_index(
        op.f("ix_leads_tenant_id_status"), "leads", ["tenant_id", "status"], unique=False
    )
    op.create_index(
        op.f("ix_leads_tenant_id_ai_intent_score"),
        "leads",
        ["tenant_id", "ai_intent_score"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leads_tenant_id_first_contacted_at"),
        "leads",
        ["tenant_id", "first_contacted_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leads_tenant_id_phone"), "leads", ["tenant_id", "phone"], unique=False
    )
    op.create_index(
        op.f("ix_leads_tenant_id_email"), "leads", ["tenant_id", "email"], unique=False
    )

    # Create call_logs table
    op.create_table(
        "call_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("lead_id", sa.String(length=36), nullable=False),
        sa.Column("channel", sa.String(length=20), nullable=False),
        sa.Column("language_used", sa.String(length=10), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("recording_url", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at", postgresql.TIMESTAMP(timezone=True), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenants.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_call_logs_id"), "call_logs", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_call_logs_tenant_id"), "call_logs", ["tenant_id"], unique=False
    )
    op.create_index(
        op.f("ix_call_logs_tenant_id_lead_id"),
        "call_logs",
        ["tenant_id", "lead_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_call_logs_tenant_id_channel"),
        "call_logs",
        ["tenant_id", "channel"],
        unique=False,
    )

    # Create site_visits table
    op.create_table(
        "site_visits",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("lead_id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("scheduled_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("assigned_user_id", sa.String(length=36), nullable=True),
        sa.Column("pickup_required", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at", postgresql.TIMESTAMP(timezone=True), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["assigned_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenants.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_site_visits_id"), "site_visits", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_site_visits_tenant_id"), "site_visits", ["tenant_id"], unique=False
    )
    op.create_index(
        op.f("ix_site_visits_tenant_id_status"),
        "site_visits",
        ["tenant_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_site_visits_tenant_id_scheduled_at"),
        "site_visits",
        ["tenant_id", "scheduled_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_site_visits_tenant_id_lead_id"),
        "site_visits",
        ["tenant_id", "lead_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_site_visits_tenant_id_project_id"),
        "site_visits",
        ["tenant_id", "project_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_site_visits_tenant_id_project_id"), table_name="site_visits")
    op.drop_index(op.f("ix_site_visits_tenant_id_lead_id"), table_name="site_visits")
    op.drop_index(op.f("ix_site_visits_tenant_id_scheduled_at"), table_name="site_visits")
    op.drop_index(op.f("ix_site_visits_tenant_id_status"), table_name="site_visits")
    op.drop_index(op.f("ix_site_visits_tenant_id"), table_name="site_visits")
    op.drop_index(op.f("ix_site_visits_id"), table_name="site_visits")
    op.drop_table("site_visits")

    op.drop_index(op.f("ix_call_logs_tenant_id_channel"), table_name="call_logs")
    op.drop_index(op.f("ix_call_logs_tenant_id_lead_id"), table_name="call_logs")
    op.drop_index(op.f("ix_call_logs_tenant_id"), table_name="call_logs")
    op.drop_index(op.f("ix_call_logs_id"), table_name="call_logs")
    op.drop_table("call_logs")

    op.drop_index(op.f("ix_leads_tenant_id_email"), table_name="leads")
    op.drop_index(op.f("ix_leads_tenant_id_phone"), table_name="leads")
    op.drop_index(op.f("ix_leads_tenant_id_first_contacted_at"), table_name="leads")
    op.drop_index(op.f("ix_leads_tenant_id_ai_intent_score"), table_name="leads")
    op.drop_index(op.f("ix_leads_tenant_id_status"), table_name="leads")
    op.drop_index(op.f("ix_leads_tenant_id"), table_name="leads")
    op.drop_index(op.f("ix_leads_id"), table_name="leads")
    op.drop_table("leads")

    op.drop_index(op.f("ix_projects_tenant_id_micro_market"), table_name="projects")
    op.drop_index(op.f("ix_projects_tenant_id_name"), table_name="projects")
    op.drop_index(op.f("ix_projects_tenant_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_id"), table_name="projects")
    op.drop_table("projects")