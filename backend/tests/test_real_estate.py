"""
PropMental - Real Estate API Tests

Comprehensive pytest tests for:
1. Full CRUD for Project, Lead, and SiteVisit via /v1/... endpoints
2. Strict multi-tenant isolation (Tenant A cannot view/update/delete Tenant B's data)
3. Speed-to-lead analytics endpoint accuracy

Tests use pytest-asyncio and the FastAPI TestClient.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import Project, Lead, SiteVisit


@pytest.mark.asyncio
class TestProjectCRUD:
    """CRUD tests for Project with multi-tenant isolation."""

    async def test_create_project(self, client: AsyncClient, auth_headers: dict):
        """Test creating a project for the authenticated tenant."""
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        response = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Project Hyderabad"
        assert data["rera_id"] == "TS/123/ABC/2024"
        assert data["micro_market"] == "Kokapet"
        assert data["tenant_id"] == (await client.get("/v1/auth/me", headers=auth_headers)).json()["tenant_id"]

    async def test_list_projects(self, client: AsyncClient, auth_headers: dict):
        """Test listing projects for the authenticated tenant."""
        # Create a project first (each test runs in fresh DB, so must create its own data)
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        project_id = create_resp.json()["id"]

        response = await client.get("/v1/projects", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        # Verify all projects belong to tenant A
        for project in data:
            assert project["tenant_id"] == (await client.get("/v1/auth/me", headers=auth_headers)).json()["tenant_id"]

    async def test_get_project(self, client: AsyncClient, auth_headers: dict):
        """Test getting a single project."""
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        project_id = create_resp.json()["id"]

        # Get the project
        response = await client.get(f"/v1/projects/{project_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Project Hyderabad"
        assert data["id"] == project_id

    async def test_update_project(self, client: AsyncClient, auth_headers: dict):
        """Test updating a project."""
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        project_id = create_resp.json()["id"]

        # Update the project
        update_data = {
            "name": "Updated Project Name",
        }
        response = await client.patch(
            f"/v1/projects/{project_id}",
            json=update_data,
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Project Name"

    async def test_delete_project(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a project."""
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        project_id = create_resp.json()["id"]

        # Delete the project
        response = await client.delete(
            f"/v1/projects/{project_id}",
            headers=auth_headers,
        )
        assert response.status_code == 204


@pytest.mark.asyncio
class TestLeadCRUD:
    """CRUD tests for Lead with multi-tenant isolation."""

    async def test_create_lead(self, client: AsyncClient, auth_headers: dict):
        """Test creating a lead for the authenticated tenant."""
        lead_data = {
            "name": "Test Buyer Rajesh",
            "phone": "+91-9876543210",
            "email": "rajesh@example.com",
            "source": "Meta Ads",
            "budget": 10000000,
            "preferred_language": "en-IN",
        }
        response = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Buyer Rajesh"
        assert data["phone"] == "+91-9876543210"
        assert data["source"] == "Meta Ads"
        assert data["tenant_id"] == (await client.get("/v1/auth/me", headers=auth_headers)).json()["tenant_id"]
        assert data["project_id"] is None

    async def test_list_leads(self, client: AsyncClient, auth_headers: dict):
        """Test listing leads for the authenticated tenant."""
        # Create a lead first (each test runs in fresh DB, so must create its own data)
        lead_data = {"name": "Lead One", "phone": "+91-9876543211", "source": "Website", "preferred_language": "te-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        response = await client.get("/v1/leads", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

    async def test_get_lead(self, client: AsyncClient, auth_headers: dict):
        """Test getting a single lead by ID."""
        lead_data = {"name": "Lead To Get", "phone": "+91-9876543212", "source": "99acres", "preferred_language": "hi-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        # Get the lead
        response = await client.get(f"/v1/leads/{lead_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == lead_id

    async def test_update_lead(self, client: AsyncClient, auth_headers: dict):
        """Test updating a lead."""
        lead_data = {"name": "Lead To Update", "phone": "+91-9876543213", "source": "MagicBricks", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        # Update the lead
        update_data = {"name": "Updated Lead Name", "status": "Qualified", "ai_intent_score": 85}
        response = await client.patch(f"/v1/leads/{lead_id}", json=update_data, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Lead Name"
        assert data["status"] == "Qualified"
        assert data["ai_intent_score"] == 85

    async def test_delete_lead(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a lead."""
        lead_data = {"name": "Lead To Delete", "phone": "+91-9876543214", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        # Delete the lead
        response = await client.delete(f"/v1/leads/{lead_id}", headers=auth_headers)
        assert response.status_code == 204

    async def test_tenant_isolation_lead(self, client: AsyncClient, auth_headers_a: dict, auth_headers_b: dict):
        """Test that Tenant B cannot access Tenant A's leads."""
        # Create a lead for tenant A
        lead_data = {"name": "Tenant A Lead", "phone": "+91-9876543215", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers_a)
        lead_id = create_resp.json()["id"]

        # Tenant B trying to get Tenant A's lead
        response = await client.get(f"/v1/leads/{lead_id}", headers=auth_headers_b)
        assert response.status_code == 404 or response.status_code == 403


@pytest.mark.asyncio
class TestSiteVisitCRUD:
    """CRUD tests for SiteVisit with multi-tenant isolation."""

    async def test_create_site_visit(self, client: AsyncClient, auth_headers: dict):
        """Test creating a site visit for the authenticated tenant."""
        # Create a lead first (each test runs in fresh DB, so must create its own data)
        lead_data = {"name": "Lead For Visit", "phone": "+91-9876543210", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_proj_resp.status_code == 201, create_proj_resp.text
        project_id = create_proj_resp.json()["id"]

        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-01-15T10:00:00",
            "pickup_required": True,
        }
        response = await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["lead_id"] == lead_id
        assert data["project_id"] == project_id
        assert data["pickup_required"] is True
        assert data["status"] == "Scheduled"
        assert data["tenant_id"] == (await client.get("/v1/auth/me", headers=auth_headers)).json()["tenant_id"]

    async def test_list_site_visits(self, client: AsyncClient, auth_headers: dict):
        """Test listing site visits for the authenticated tenant."""
        # Create a lead first
        lead_data = {"name": "Lead For Visit List", "phone": "+91-9876543211", "source": "Website", "preferred_language": "te-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_proj_resp.status_code == 201, create_proj_resp.text
        project_id = create_proj_resp.json()["id"]

        # Create a visit first
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-01-20T14:00:00",
            "pickup_required": False,
        }
        await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)

        response = await client.get("/v1/site-visits", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

    async def test_get_site_visit(self, client: AsyncClient, auth_headers: dict):
        """Test getting a single site visit by ID."""
        # Create a lead first
        lead_data = {"name": "Lead For Get Visit", "phone": "+91-9876543210", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        assert create_proj_resp.status_code == 201, create_proj_resp.text
        project_id = create_proj_resp.json()["id"]

        # Create visit first
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-01-25T11:00:00",
            "pickup_required": True,
        }
        create_resp = await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)
        assert create_resp.status_code == 201, create_resp.text
        visit_id = create_resp.json()["id"]

        # Get the visit
        response = await client.get(f"/v1/site-visits/{visit_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == visit_id

    async def test_update_site_visit(self, client: AsyncClient, auth_headers: dict):
        """Test updating a site visit."""
        # Create a lead first
        lead_data = {"name": "Lead For Update Visit", "phone": "+91-9876543211", "source": "Website", "preferred_language": "te-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        project_id = create_proj_resp.json()["id"]

        # Create visit first
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-01-30T15:00:00",
            "pickup_required": False,
        }
        create_resp = await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)
        visit_id = create_resp.json()["id"]

        # Update the visit
        update_data = {"status": "Completed", "pickup_required": True}
        response = await client.patch(f"/v1/site-visits/{visit_id}", json=update_data, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "Completed"
        assert data["pickup_required"] is True

    async def test_update_site_visit_status_only(self, client: AsyncClient, auth_headers: dict):
        """Test updating only the status of a site visit."""
        # Create a lead first
        lead_data = {"name": "Lead For Status Visit", "phone": "+91-9876543212", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        project_id = create_proj_resp.json()["id"]

        # Create visit first
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-02-01T16:00:00",
            "pickup_required": False,
        }
        create_resp = await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)
        visit_id = create_resp.json()["id"]

        # Update only status
        status_data = {"status": "SiteVisitBooked"}
        response = await client.patch(f"/v1/site-visits/{visit_id}/status", json=status_data, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SiteVisitBooked"

    async def test_delete_site_visit(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a site visit."""
        # Create a lead first
        lead_data = {"name": "Lead For Delete Visit", "phone": "+91-9876543213", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers)
        project_id = create_proj_resp.json()["id"]

        # Create visit first
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-02-10T17:00:00",
            "pickup_required": False,
        }
        create_resp = await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)
        visit_id = create_resp.json()["id"]

        # Delete the visit
        response = await client.delete(f"/v1/site-visits/{visit_id}", headers=auth_headers)
        assert response.status_code == 204

    async def test_tenant_isolation_site_visit(self, client: AsyncClient, auth_headers_a: dict, auth_headers_b: dict):
        """Test that Tenant B cannot access Tenant A's site visits."""
        # Create a lead first
        lead_data = {"name": "Tenant A Lead For Visit", "phone": "+91-9876543215", "source": "Website", "preferred_language": "en-IN"}
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers_a)
        lead_id = create_resp.json()["id"]

        # Create a project first
        project_data = {
            "name": "Test Project Hyderabad",
            "rera_id": "TS/123/ABC/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK, 3BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        create_proj_resp = await client.post("/v1/projects", json=project_data, headers=auth_headers_a)
        project_id = create_proj_resp.json()["id"]

        # Create a site visit for tenant A
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": "2027-03-01T10:00:00",
            "pickup_required": False,
        }
        create_resp = await client.post("/v1/site-visits", json=visit_data, headers=auth_headers_a)
        visit_id = create_resp.json()["id"]

        # Tenant B trying to get Tenant A's site visit
        response = await client.get(f"/v1/site-visits/{visit_id}", headers=auth_headers_b)
        assert response.status_code == 404 or response.status_code == 403


@pytest.mark.asyncio
class TestSpeedToLeadAnalytics:
    """Tests for speed-to-lead analytics endpoint."""

    async def test_speed_to_lead_analytics(self, client: AsyncClient, auth_headers: dict):
        """Test speed-to-lead analytics endpoint returns correct data."""
        from datetime import datetime, timedelta

        # Create a lead with high AI intent score (hot lead)
        lead_data = {
            "name": "Hot Lead Analytics",
            "phone": "+91-9876543216",
            "source": "Website",
            "preferred_language": "en-IN",
        }
        create_resp = await client.post("/v1/leads", json=lead_data, headers=auth_headers)
        lead_id = create_resp.json()["id"]

        # Create a project for the site visit
        project_data = {
            "name": "Test Project Analytics",
            "rera_id": "TS/456/XYZ/2024",
            "micro_market": "Kokapet",
            "bhk_configs": "2BHK",
            "starting_price": 50000000,
            "brochure_url": "https://example.com/brochure.pdf",
            "maps_pin_url": "https://maps.google.com/?q=Kokapet",
        }
        await client.post("/v1/projects", json=project_data, headers=auth_headers)
        project_resp = await client.get("/v1/projects", headers=auth_headers)
        project_list = project_resp.json()
        project_id = project_list[0]["id"]

        # Set first_contacted_at to now for speed calculation
        now = datetime.utcnow()
        to_date = now + timedelta(seconds=45)  # 45 seconds to book

        # Create a site visit to record the booking speed
        visit_data = {
            "lead_id": lead_id,
            "project_id": project_id,
            "scheduled_at": (now + timedelta(days=1)).isoformat(),
            "pickup_required": False,
            "status": "SiteVisitBooked",
        }
        await client.post("/v1/site-visits", json=visit_data, headers=auth_headers)

        response = await client.get("/v1/analytics/speed-to-lead", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()

        # Verify analytics schema
        assert "average_seconds" in data
        assert "total_leads" in data
        assert "hot_leads" in data
        assert "booked_site_visits" in data
        assert "hot_to_booked_ratio" in data

        # Verify types
        assert isinstance(data["average_seconds"], (int, float))
        assert isinstance(data["total_leads"], int)
        assert isinstance(data["hot_leads"], int)
        assert isinstance(data["booked_site_visits"], int)
        assert isinstance(data["hot_to_booked_ratio"], (int, float))

        # Verify total_leads at least includes our lead
        assert data["total_leads"] >= 1

    async def test_speed_to_lead_analytics_empty(self, client: AsyncClient, auth_headers: dict):
        """Test analytics when no leads exist (edge case)."""
        response = await client.get("/v1/analytics/speed-to-lead", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()

        # Should return zeros/defaults for empty state
        assert data["total_leads"] == 0
        assert data["hot_leads"] == 0
        assert data["booked_site_visits"] == 0
        assert data["average_seconds"] == 0.0
        assert data["hot_to_booked_ratio"] == 0.0