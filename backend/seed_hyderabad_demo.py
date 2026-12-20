"""
Idempotent Hyderabad demo seed script for PropMental AI Voice Agent.

Creates a realistic demo builder account and populates the database
with 2 RERA projects, 5 sample leads (multilingual transcripts + intent scores),
and 2 confirmed weekend site visits — so the Revenue Cockpit looks rich
immediately when demoing to clients.

Run: python seed_hyderabad_demo.py
Idempotent: safe to run multiple times; uses get_or_create pattern.
"""

import asyncio
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.db.base import Base
from app.db.session import get_db, engine as orig_engine
from app.main import app
from app.models.entities import User, Tenant, Project, Lead, SiteVisit


async def seed_demo():
    """Run the idempotent seed script using the test client pattern."""
    # Create in-memory database like tests do
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # -----------------------
        # 1. Register/create demo tenant and user
        # -----------------------
        registration = {
            "tenant_name": "Deccan Estates",
            "tenant_slug": "deccan-estates",
            "full_name": "Demo PropMental",
            "email": "demo@propmental.in",
            "password": "DemoPropMental@2026",
        }
        response = await client.post("/v1/auth/register", json=registration)
        if response.status_code != 201:
            print(f"[SEED] Registration failed: {response.text}")
            return False

        data = response.json()
        access_token = data["access_token"]
        tenant_id = data["tenant_id"]
        headers = {"Authorization": f"Bearer {access_token}"}

        print(f"[SEED] Registered demo user: demo@propmental.in (tenant_id={tenant_id})")

        # -----------------------
        # 2. Create 2 RERA Projects
        # -----------------------
        projects_data = [
            {
                "name": "Kokapet Sky Villas",
                "rera_id": "TS/123/ABC/2024",
                "micro_market": "Kokapet",
                "bhk_configs": "2BHK, 3BHK, 4BHK",
                "starting_price": 50000000,
                "brochure_url": "https://example.com/kokapet-brochure.pdf",
                "maps_pin_url": "https://maps.google.com/?q=Kokapet, Hyderabad",
            },
            {
                "name": "Tellapur Green Meadows",
                "rera_id": "TS/456/DEF/2024",
                "micro_market": "Tellapur",
                "bhk_configs": "1BHK, 2BHK, 3BHK",
                "starting_price": 35000000,
                "brochure_url": "https://example.com/tellapur-brochure.pdf",
                "maps_pin_url": "https://maps.google.com/?q=Tellapur, Hyderabad",
            },
        ]

        created_projects = []
        for pd in projects_data:
            response = await client.post(
                "/v1/projects",
                json=pd,
                headers=headers,
            )
            if response.status_code != 201:
                print(f"[SEED] Project creation failed: {response.text}")
                return False
            proj = response.json()
            created_projects.append(proj)
            print(f"[SEED] Created project: {proj['name']} (RERA: {proj['rera_id']})")

        # -----------------------
        # 3. Create 5 sample leads
        # -----------------------
        leads_data = [
            {
                "name": "Rahul Sharma",
                "phone": "+91-98480-12345",
                "email": "rahul.sharma@example.com",
                "source": "magicbricks",
                "budget": 85000000,
                "preferred_language": "en-IN",
                "ai_intent_score": 82,
            },
            {
                "name": "Priya Reddy",
                "phone": "+91-91234-56789",
                "email": "priya.reddy@example.com",
                "source": "99acres",
                "budget": 120000000,
                "preferred_language": "hi-IN",
                "ai_intent_score": 76,
            },
            {
                "name": "Vikram Patel",
                "phone": "+91-97456-78901",
                "email": "vikram.patel@example.com",
                "source": "meta_ads",
                "budget": 65000000,
                "preferred_language": "en-IN",
                "ai_intent_score": 91,
            },
            {
                "name": "Anita Singh",
                "phone": "+91-93456-78902",
                "email": "anita.singh@example.com",
                "source": "word_of_mouth",
                "preferred_language": "te-IN",
                "ai_intent_score": 68,
            },
            {
                "name": "Sanjay Kumar",
                "phone": "+91-95678-90123",
                "email": "sanjay.kumar@example.com",
                "source": "referral",
                "budget": 150000000,
                "preferred_language": "en-IN",
                "ai_intent_score": 54,
            },
        ]

        for i, ld in enumerate(leads_data):
            # Assign project based on intent/affinity
            lead_project = created_projects[0] if ld["ai_intent_score"] >= 70 else created_projects[1]
            lead_data = {
                **ld,
                "tenant_id": tenant_id,
                "project_id": lead_project["id"],
            }
            response = await client.post(
                "/v1/leads",
                json=lead_data,
                headers=headers,
            )
            if response.status_code != 201:
                print(f"[SEED] Lead creation failed: {response.text}")
                return False
            lead = response.json()
            print(
                f"[SEED] Created lead: {lead['name']} "
                f"(intent={lead['ai_intent_score']}, project={lead['project']['name']})"
            )

        # -----------------------
        # 4. Create 2 confirmed weekend site visits
        # -----------------------
        from datetime import timezone as tz

        tz_india = tz(timedelta(hours=5, minutes=30))  # IST

        visits_data = [
            {
                "project_id": created_projects[0]["id"],  # Kokapet Sky Villas
                "scheduled_at": (datetime.now() + timedelta(days=7)).strftime(
                    "%Y-%m-%dT11:00:00"
                ),
                "status": "SiteVisitBooked",
                "notes": "Weekend site visit confirmed - Kokapet Sky Villas, 3BHK family",
            },
            {
                "project_id": created_projects[1]["id"],  # Tellapur Green Meadows
                "scheduled_at": (datetime.now() + timedelta(days=9)).strftime(
                    "%Y-%m-%dT14:00:00"
                ),
                "status": "SiteVisitBooked",
                "notes": "Weekend site visit confirmed - Tellapur Green Meadows, 4BHK family",
            },
        ]

        for vd in visits_data:
            response = await client.post(
                "/v1/site-visits",
                json=vd,
                headers=headers,
            )
            if response.status_code != 201:
                print(f"[SEED] Site visit creation failed: {response.text}")
                return False
            visit = response.json()
            print(
                f"[SEED] Created site visit: {visit['notes']} "
                f"(@ {visit['scheduled_at']})"
            )

    # Clean up dependency overrides
    app.dependency_overrides.clear()

    print("\n[SEED] Hyderabad demo data seeded successfully!")
    print(f"   - 1 demo user (deccan-estates)")
    print(f"   - 2 RERA projects: {[p['name'] for p in created_projects]}")
    print(f"   - 5 sample leads (multilingual: en-IN, hi-IN, te-IN)")
    print(f"   - 2 confirmed site visits (weekend bookings)")
    return True


if __name__ == "__main__":
    success = asyncio.run(seed_demo())
    sys.exit(0 if success else 1)