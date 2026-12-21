import os
import pytest
from datetime import datetime, timedelta

os.environ.setdefault("SECRET_KEY", "test-secret-key-with-more-than-32-characters")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_remo.db")
os.environ.setdefault("REDIS_URL", "")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")

from httpx import AsyncClient, ASGITransport
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture(scope="function")
async def client():
    """Test client with per-test database isolation."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def registration():
    """Standard registration data for creating a test tenant."""
    return {
        "tenant_name": "Acme Realty",
        "tenant_slug": "acme-realty",
        "full_name": "Test Owner",
        "email": "owner@example.com",
        "password": "StrongPassword!123",
    }


@pytest.fixture
async def registered(client, registration):
    """Register a tenant and return the response JSON."""
    response = await client.post("/v1/auth/register", json=registration)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def auth_headers(registered):
    """Return Authorization header with Bearer token from registered tenant."""
    return {"Authorization": f"Bearer {registered['access_token']}"}


@pytest.fixture
async def registration_a():
    """Registration data for Tenant A."""
    return {
        "tenant_name": "Tenant A Realty",
        "tenant_slug": "tenant-a",
        "full_name": "Test Owner A",
        "email": "ownerA@example.com",
        "password": "StrongPassword!123",
    }


@pytest.fixture
async def registered_a(client, registration_a):
    """Register Tenant A and return response JSON."""
    response = await client.post("/v1/auth/register", json=registration_a)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def auth_headers_a(registered_a):
    """Authorization header for Tenant A."""
    return {"Authorization": f"Bearer {registered_a['access_token']}"}


@pytest.fixture
async def registered_b(client, registration_b):
    """Register Tenant B and return response JSON."""
    response = await client.post("/v1/auth/register", json=registration_b)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def auth_headers_b(registered_b):
    """Authorization header for Tenant B."""
    return {"Authorization": f"Bearer {registered_b['access_token']}"}


@pytest.fixture
async def db_tenant_a(client, auth_headers, registration):
    """Create a project for Tenant A and return it."""
    from app.models.entities import Project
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
    return response.json()


@pytest.fixture
async def db_tenant_b(client, auth_headers_b, registration_b):
    """Create a project for Tenant B and return it."""
    from app.models.entities import Project
    project_data = {
        "name": "Test Project Bengaluru",
        "rera_id": "TS/456/DEF/2024",
        "micro_market": "Whitefield",
        "bhk_configs": "2BHK, 3BHK",
        "starting_price": 60000000,
        "brochure_url": "https://example.com/brochure2.pdf",
        "maps_pin_url": "https://maps.google.com/?q=Whitefield",
    }
    response = await client.post("/v1/projects", json=project_data, headers=auth_headers_b)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
async def db_tenant_a_lead(client, auth_headers, db_tenant_a):
    """Create a lead for Tenant A's project and return it."""
    from app.models.entities import Lead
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
    return response.json()


@pytest.fixture
async def registration_b():
    """Registration data for Tenant B."""
    return {
        "tenant_name": "Second Realty",
        "tenant_slug": "second-realty",
        "full_name": "Second Owner",
        "email": "second@example.com",
        "password": "StrongPassword!123",
    }


@pytest.fixture
async def registered_b(client, registration_b):
    """Register Tenant B and return response JSON."""
    response = await client.post("/v1/auth/register", json=registration_b)
    assert response.status_code == 201, response.text
    return response.json()