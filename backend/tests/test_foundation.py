import pytest


@pytest.mark.asyncio
async def test_health(client):
    r=await client.get("/health"); assert r.status_code==200 and r.json()["status"]=="ok"
@pytest.mark.asyncio
async def test_ready(client):
    r=await client.get("/ready"); assert r.status_code in (200,503)
@pytest.mark.asyncio
async def test_register_and_login(client,registration):
    r=await client.post("/v1/auth/register",json=registration); assert r.status_code==201
    login=await client.post("/v1/auth/login",json={"email":registration["email"],"password":registration["password"],"tenant_slug":registration["tenant_slug"]})
    assert login.status_code==200 and login.json()["access_token"]
@pytest.mark.asyncio
async def test_refresh_rotation(client,registered):
    first=registered["refresh_token"]; r=await client.post("/v1/auth/refresh",json={"refresh_token":first}); assert r.status_code==200
    assert r.json()["refresh_token"]!=first
    replay=await client.post("/v1/auth/refresh",json={"refresh_token":first}); assert replay.status_code==401
@pytest.mark.asyncio
async def test_authenticated_tenant_scope(client,registered):
    headers={"Authorization":f"Bearer {registered['access_token']}"}
    r=await client.get("/v1/tenants/me",headers=headers); assert r.status_code==200 and r.json()["slug"]=="acme-realty"
@pytest.mark.asyncio
async def test_auth_required(client):
    r=await client.get("/v1/users"); assert r.status_code==401
@pytest.mark.asyncio
async def test_validation_error(client):
    r=await client.post("/v1/auth/register",json={"email":"not-an-email"}); assert r.status_code==422
@pytest.mark.asyncio
async def test_idor_returns_404(client,registered):
    headers={"Authorization":f"Bearer {registered['access_token']}"}
    r=await client.get("/v1/users/00000000-0000-0000-0000-000000000001",headers=headers); assert r.status_code==404
@pytest.mark.asyncio
async def test_logout_revokes_refresh(client,registered):
    token=registered["refresh_token"]; r=await client.post("/v1/auth/logout",json={"refresh_token":token}); assert r.status_code==204
    r=await client.post("/v1/auth/refresh",json={"refresh_token":token}); assert r.status_code==401
@pytest.mark.asyncio
async def test_tenant_creation_endpoint(client,registered):
    headers={"Authorization":f"Bearer {registered['access_token']}"}
    r=await client.post("/v1/tenants",headers=headers,json={"name":"Second Realty","slug":"second-realty"})
    assert r.status_code==201 and r.json()["slug"]=="second-realty"
@pytest.mark.asyncio
async def test_cross_tenant_user_id_is_not_disclosed(client):
    first={"tenant_name":"First Realty","tenant_slug":"first-realty","full_name":"First Owner","email":"first@example.com","password":"StrongPassword!123"}
    second={"tenant_name":"Second Realty","tenant_slug":"second-realty","full_name":"Second Owner","email":"second@example.com","password":"StrongPassword!123"}
    a=(await client.post("/v1/auth/register",json=first)).json()
    b=(await client.post("/v1/auth/register",json=second)).json()
    headers_a={"Authorization":f"Bearer {a['access_token']}"}
    headers_b={"Authorization":f"Bearer {b['access_token']}"}
    created=await client.post("/v1/users",headers=headers_a,json={"email":"staff@first.example","full_name":"First Staff"})
    assert created.status_code==201
    user_id=created.json()["id"]
    denied=await client.get(f"/v1/users/{user_id}",headers=headers_b)
    assert denied.status_code==404
@pytest.mark.asyncio
async def test_invitation_token_activates_user(client,registered):
    headers={"Authorization":f"Bearer {registered['access_token']}"}
    invited=await client.post("/v1/users",headers=headers,json={"email":"invite@example.com","full_name":"Invited User"})
    assert invited.status_code==201
    token=invited.json()["mock_invitation_token"]
    accepted=await client.post("/v1/auth/invitation-accept",json={"token":token,"password":"AnotherStrongPassword!123"})
    assert accepted.status_code==200
    login=await client.post("/v1/auth/login",json={"email":"invite@example.com","password":"AnotherStrongPassword!123","tenant_slug":"acme-realty"})
    assert login.status_code==200
