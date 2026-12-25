"""
PropMental - Main Application Entry Point

FastAPI application configuration with tenant-isolated routing.
Registers all API v1 routers including real estate CRUD endpoints.
Uses `current_user` from `app.api.deps` which validates JWT and extracts `user.tenant_id`.
"""

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.api.deps import current_user
from app.db.session import init_db

# Import routers
from app.api.v1 import api_router
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.tenants import router as tenants_router

app = FastAPI(
    title="PropMental - Real Estate Revenue Protection OS",
    description="Multi-tenant real estate automation platform for Indian builders and channel partners",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS configuration - allow Railway domains and configured origins
# Railway frontend uses *.up.railway.app domains
# allow_origin_regex only accepts pattern, not string list
railway_origin_regex = r"https://.*\.up\.railway\.app"

# Build combined origins list with Railway pattern
origins = ["http://localhost:3000", "http://localhost:5173"]
# Add any configured origins from env
if hasattr(settings.cors_origin_list, '__iter__'):
    origins.extend(settings.cors_origin_list)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=railway_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    """Initialize database connection pools and run migrations."""
    await init_db()


@app.get("/", include_in_schema=False)
async def root():
    """Root health check endpoint."""
    return {"message": "PropMental API is running", "version": "2.0.0"}


# Register all v1 API routes
# The api_router includes: /projects, /leads, /site-visits, /analytics/speed-to-lead
# Router already has /api/v1 prefix internally, so no need to add it here again
app.include_router(api_router)

# Auth routes under /v1 prefix so tests can reach /v1/auth/register
app.include_router(auth_router, prefix="/v1")

# Users and Tenants endpoints
app.include_router(users_router, prefix="/v1")
app.include_router(tenants_router, prefix="/v1")

# Health check endpoints (no tenant isolation needed)
from app.api.health import router as health_router
app.include_router(health_router)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )