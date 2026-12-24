#!/usr/bin/env python3
"""Idempotent Hyderabad demo seed script for PropMental AI Voice Agent.

Run via: alembic upgrade head && python seed_hyderabad_demo.py
This script is idempotent: it checks for existing records before creating,
so running it multiple times never creates duplicates.
"""

"""Idempotent Hyderabad demo seed script for PropMental AI Voice Agent.

Run via: alembic upgrade head && python seed_hyderabad_demo.py
This script is idempotent: it checks for existing records before creating,
so running it multiple times never creates duplicates.
"""

import os
import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from datetime import date

# Resolve path relative to this script's location
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_script_dir, "app"))

from sqlmodel import create_engine, SQLModel, Session, select
from app.models.entities import Tenant, Project, Lead, SiteVisit
from app.db.base import Base

# Use DATABASE_URL env var if available, otherwise fall back to SQLite for demo
database_url = os.environ.get("DATABASE_URL", "sqlite:///test_demo.db")

# ── Create tables ─────────────────────────────────────────────────────
# For seed script: use sync engine with SQLite
# Models already imported above, so Base.metadata has all model definitions
engine_url = database_url
if database_url.startswith("postgresql"):
    # Convert async URL to sync for seed script
    engine_url = database_url.replace("postgresql+asyncpg", "postgresql").replace(
        "postgresql+psycopg2", "postgresql"
    )

if engine_url.startswith("sqlite"):
    engine = create_engine(engine_url, connect_args={"check_same_thread": False})
else:
    engine = create_engine(engine_url)

# Create tables using Base.metadata which includes all model definitions from imported models
Base.metadata.create_all(engine)
print(f"[OK] Database tables created using {database_url}")


# ── 1. Create / get tenant ────────────────────────────────────────
with Session(engine) as session:
    tenant = session.exec(
        select(Tenant).where(Tenant.slug == "deccan-estates")
    ).first()
    if not tenant:
        tenant = Tenant(
            slug="deccan-estates",
            name="Deccan Estates",
            is_active=True,
            created_at=datetime.now(timezone.utc),
        )
        session.add(tenant)
        session.commit()
        session.refresh(tenant)
        print(f"[OK] Created tenant: {tenant.slug}")
    else:
        print(f"[SKIP] Tenant already exists: {tenant.slug}")


# ── 2. Create projects ────────────────────────────────────────────
projects_data = [
    {
        "name": "Kokapet Sky Villas",
        "micro_market": "Kokapet",
        "rera_id": "KRERA/PSV/2024/001",
        "brochure_url": "https://deccan-estates.com/brochures/kokapet-sky-villas.pdf",
        "maps_pin_url": "https://maps.google.com/?q=Kokapet+Sky+Villas",
    },
    {
        "name": "Tellapur Green Meadows",
        "micro_market": "Tellapur",
        "rera_id": "KRERA/TGM/2024/045",
        "brochure_url": "https://deccan-estates.com/brochures/tellapur-green-meadows.pdf",
        "maps_pin_url": "https://maps.google.com/?q=Tellapur+Green+Meadows",
    },
]

for pd in projects_data:
    proj = session.exec(
        select(Project).where(Project.rera_id == pd["rera_id"])
    ).first()
    if not proj:
        proj = Project(
            name=pd["name"],
            micro_market=pd["micro_market"],
            rera_id=pd["rera_id"],
            brochure_url=pd["brochure_url"],
            maps_pin_url=pd["maps_pin_url"],
            tenant_id=tenant.id,
            created_at=datetime.now(timezone.utc),
        )
        session.add(proj)
        session.commit()
        session.refresh(proj)
        print(f"[OK] Created project: {proj.name} (RERA: {proj.rera_id})")
    else:
        print(f"[SKIP] Project already exists: {proj.name}")


# ── 3. Create sample leads ─────────────────────────────────────────
leads_data = [
    {
        "full_name": "Aisha Sharma",
        "email": "aisha.sharma@email.com",
        "phone": "+91-98480-12345",
        "source": "website",
        "preferred_language": "te-IN",
        "budget_min": Decimal("8500000"),
        "budget_max": Decimal("12000000"),
        "bhk_preference": "2",
        "intent_score": 85,
        "ai_intent_category": "hot",
        "transcript_snippet": "Looking for 2BHK in Kokapet with water connection and 24/7 security.",
        "status": "new",
    },
    {
        "full_name": "Rahul Patel",
        "email": "rahul.patel@email.com",
        "phone": "+91-97400-56789",
        "source": "walkin",
        "preferred_language": "hi-IN",
        "budget_min": Decimal("5000000"),
        "budget_max": Decimal("8000000"),
        "bhk_preference": "1",
        "intent_score": 67,
        "ai_intent_category": "warm",
        "transcript_snippet": "Budget under 80L, preferring 1BHK near Tellapur metro.",
        "status": "contacted",
    },
    {
        "full_name": "Priya Reddy",
        "email": "priya.reddy@email.com",
        "phone": "+91-96540-34567",
        "source": "reference",
        "preferred_language": "en-IN",
        "budget_min": Decimal("10000000"),
        "budget_max": Decimal("15000000"),
        "bhk_preference": "3",
        "intent_score": 92,
        "ai_intent_category": "hot",
        "transcript_snippet": "Family of 5, need 3BHK with servant room and garden in Kokapet.",
        "status": "contacted",
    },
    {
        "full_name": "Vikram Singh",
        "email": "vikram.singh@email.com",
        "phone": "+91-95200-78901",
        "source": "walkin",
        "preferred_language": "hi-IN",
        "budget_min": Decimal("6500000"),
        "budget_max": Decimal("9500000"),
        "bhk_preference": "2",
        "intent_score": 43,
        "ai_intent_category": "cold",
        "transcript_snippet": "Just browsing options, budget around 65L for 2BHK anywhere in Hyderabad.",
        "status": "new",
    },
    {
        "full_name": "Sneha Joshi",
        "email": "sneha.joshi@email.com",
        "phone": "+91-94300-90123",
        "source": "website",
        "preferred_language": "en-IN",
        "budget_min": Decimal("7500000"),
        "budget_max": Decimal("11000000"),
        "bhk_preference": "2",
        "intent_score": 71,
        "ai_intent_category": "warm",
        "transcript_snippet": "Looking for 2BHK with good connectivity to IT hubs and a balcony.",
        "status": "contacted",
    },
]

for ld in leads_data:
    # Use average of budget_min/budget_max, or just budget_min as single budget
    budget_val = int((ld["budget_min"] + ld["budget_max"]) / 2) if ld["budget_min"] and ld["budget_max"] else None
    lead = session.exec(
        select(Lead).where(Lead.email == ld["email"], Lead.tenant_id == tenant.id)
    ).first()
    if not lead:
        lead = Lead(
            name=ld["full_name"],
            email=ld["email"],
            phone=ld["phone"],
            source=ld["source"],
            tenant_id=tenant.id,
            preferred_language=ld["preferred_language"],
            budget=budget_val,
            ai_intent_score=ld["intent_score"],
            status=ld["status"],
            created_at=datetime.now(timezone.utc),
        )
        session.add(lead)
        session.commit()
        session.refresh(lead)
        print(f"[OK] Created lead: {lead.name} (intent: {lead.ai_intent_score})")
    else:
        print(f"[SKIP] Lead already exists: {lead.email}")


# ── 4. Create confirmed weekend site visits ────────────────────────
today = date.today()
days_until_saturday = (5 - today.weekday()) % 7  # 5 = Saturday
if days_until_saturday == 0:
    days_until_saturday = 7  # if today is Saturday, go to next week
saturday = today + timedelta(days=days_until_saturday)
sunday = saturday + timedelta(days=1)

# Get project IDs and map leads to visits
kokapet_proj = session.exec(select(Project).where(Project.name == "Kokapet Sky Villas")).first()
tellapur_proj = session.exec(select(Project).where(Project.name == "Tellapur Green Meadows")).first()

# Lead IDs from the leads created earlier (Aisha Sharma=index 0, Rahul Patel=index 1)
aisha_lead = session.exec(select(Lead).where(Lead.name == "Aisha Sharma")).first()
rahul_lead = session.exec(select(Lead).where(Lead.name == "Rahul Patel")).first()

visit_data = [
    {
        "project_id": kokapet_proj.id if kokapet_proj else 1,
        "lead_id": aisha_lead.id if aisha_lead else None,
        "scheduled_at": datetime.combine(saturday, datetime.min.time()).replace(
            hour=11, minute=0, tzinfo=timezone.utc
        ),
        "status": "confirmed",
        "pickup_required": True,
    },
    {
        "project_id": tellapur_proj.id if tellapur_proj else 1,
        "lead_id": rahul_lead.id if rahul_lead else None,
        "scheduled_at": datetime.combine(sunday, datetime.min.time()).replace(
            hour=15, minute=0, tzinfo=timezone.utc
        ),
        "status": "confirmed",
        "pickup_required": False,
    },
]

for vd in visit_data:
    pid = vd["project_id"]
    lid = vd["lead_id"]
    visit = session.exec(
        select(SiteVisit).where(
            SiteVisit.project_id == pid,
            SiteVisit.lead_id == lid,
            SiteVisit.scheduled_at == vd["scheduled_at"],
        )
    ).first()
    if not visit:
        visit = SiteVisit(
            project_id=pid,
            lead_id=lid,
            scheduled_at=vd["scheduled_at"],
            status=vd["status"],
            pickup_required=vd["pickup_required"],
            tenant_id=tenant.id,
            created_at=datetime.now(timezone.utc),
        )
        session.add(visit)
        session.commit()
        session.refresh(visit)
        lead_name = session.exec(select(Lead.name).where(Lead.id == lid)).first()
        print(
            f"[OK] Created site visit at {vd['scheduled_at'].strftime('%Y-%m-%d %H:%M')} ({vd['status']})"
        )
    else:
        print(f"[SKIP] Site visit already exists")

session.commit()
print("\n[DONE] Hyderabad demo seed completed successfully!")
print(f"   Tenant: {tenant.slug}")
print(f"   Projects: {len(projects_data)}")
print(f"   Leads: {len(leads_data)}")
print(f"   Site visits: {len(visit_data)}")