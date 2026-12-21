#!/usr/bin/env python3
"""Idempotent Hyderabad demo seed script for PropMental AI Voice Agent."""

import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from datetime import date

from sqlmodel import SQLModel, create_engine, Session, select

sys.path.insert(0, "/d/ai_voice_agent/backend")

from app.models.entities import Tenant, Project, Lead, SiteVisit


# ── Create tables ─────────────────────────────────────────────────────
engine = create_engine("sqlite:///test_demo.db", connect_args={"check_same_thread": False})

SQLModel.metadata.create_all(engine)
print("[OK] Database tables created")


with Session(engine) as session:
    # ── 1. Create / get tenant ────────────────────────────────────────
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
            "location": "Kokapet, Hyderabad",
            "rera_id": "KRERA/PSV/2024/001",
            "brochure_url": "https://deccan-estates.com/brochures/kokapet-sky-villas.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet+Sky+Villas",
        },
        {
            "name": "Tellapur Green Meadows",
            "location": "Tellapur, Hyderabad",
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
                location=pd["location"],
                rera_id=pd["rera_id"],
                brochure_url=pd["brochure_url"],
                maps_pin_url=pd["maps_pin_url"],
                tenant_id=tenant.id,
                is_active=True,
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
        lead = session.exec(
            select(Lead).where(Lead.email == ld["email"], Lead.tenant_id == tenant.id)
        ).first()
        if not lead:
            lead = Lead(
                full_name=ld["full_name"],
                email=ld["email"],
                phone=ld["phone"],
                source=ld["source"],
                tenant_id=tenant.id,
                preferred_language=ld["preferred_language"],
                budget_min=ld["budget_min"],
                budget_max=ld["budget_max"],
                bhk_preference=ld["bhk_preference"],
                intent_score=ld["intent_score"],
                ai_intent_category=ld["ai_intent_category"],
                transcript_snippet=ld["transcript_snippet"],
                status=ld["status"],
                created_at=datetime.now(timezone.utc),
            )
            session.add(lead)
            session.commit()
            session.refresh(lead)
            print(f"[OK] Created lead: {lead.full_name} (intent: {lead.intent_score})")
        else:
            print(f"[SKIP] Lead already exists: {lead.email}")

    # ── 4. Create confirmed weekend site visits ────────────────────────
    today = date.today()
    days_until_saturday = (5 - today.weekday()) % 7  # 5 = Saturday
    if days_until_saturday == 0:
        days_until_saturday = 7  # if today is Saturday, go to next week
    saturday = today + timedelta(days=days_until_saturday)
    sunday = saturday + timedelta(days=1)

    # Get project IDs
    kokapet_proj = session.exec(select(Project).where(Project.name == "Kokapet Sky Villas")).first()
    tellapur_proj = session.exec(select(Project).where(Project.name == "Tellapur Green Meadows")).first()

    visit_data = [
        {
            "project_id": kokapet_proj.id if kokapet_proj else 1,
            "visitor_name": "Aisha Sharma",
            "visit_datetime": datetime.combine(saturday, datetime.min.time()).replace(
                hour=11, minute=0, tzinfo=timezone.utc
            ),
            "status": "confirmed",
            "party_size": 2,
        },
        {
            "project_id": tellapur_proj.id if tellapur_proj else 1,
            "visitor_name": "Rahul Patel",
            "visit_datetime": datetime.combine(sunday, datetime.min.time()).replace(
                hour=15, minute=0, tzinfo=timezone.utc
            ),
            "status": "confirmed",
            "party_size": 1,
        },
    ]

    for vd in visit_data:
        pid = vd["project_id"]
        visit = session.exec(
            select(SiteVisit).where(
                SiteVisit.project_id == pid,
                SiteVisit.visit_datetime == vd["visit_datetime"],
            )
        ).first()
        if not visit:
            visit = SiteVisit(
                project_id=pid,
                visitor_name=vd["visitor_name"],
                visit_datetime=vd["visit_datetime"],
                status=vd["status"],
                party_size=vd["party_size"],
                tenant_id=tenant.id,
                created_at=datetime.now(timezone.utc),
            )
            session.add(visit)
            session.commit()
            session.refresh(visit)
            print(
                f"[OK] Created site visit: {vd['visitor_name']} at {vd['visit_datetime'].strftime('%Y-%m-%d %H:%M')} "
                f"({vd['status']})"
            )
        else:
            print(f"[SKIP] Site visit already exists: {visit.visitor_name}")

    session.commit()
    print("\n[DONE] Hyderabad demo seed completed successfully!")
    print(f"   Tenant: {tenant.slug}")
    print(f"   Projects: {len(projects_data)}")
    print(f"   Leads: {len(leads_data)}")
    print(f"   Site visits: {len(visit_data)}")
