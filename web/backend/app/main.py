"""FastAPI application entry point for Topic Hub Web Backend."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from web.backend.app.config import get_settings
from web.backend.app.dependencies import init_dependencies, close_dependencies
from web.backend.app.scheduler import init_scheduler, start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Initialize database, cache, queue, and scheduler
    - Shutdown: Clean up resources and stop scheduler
    """
    # Startup
    settings = get_settings()

    # Initialize dependencies (database, queue, cache)
    init_dependencies(settings)

    # Initialize and start scheduler
    init_scheduler()
    start_scheduler()

    yield

    # Shutdown
    stop_scheduler()
    close_dependencies()


# Create FastAPI application
settings = get_settings()

app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API routers
from web.backend.app.api.v1 import topics, platforms, stats

app.include_router(topics.router, prefix="/api/v1/topics", tags=["topics"])
app.include_router(platforms.router, prefix="/api/v1/platforms", tags=["platforms"])
app.include_router(stats.router, prefix="/api/v1/stats", tags=["stats"])


@app.get("/")
async def root():
    """Root endpoint - API information."""
    return {
        "name": settings.api_title,
        "version": settings.api_version,
        "description": settings.api_description,
        "docs": "/docs",
        "api_prefix": "/api/v1"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    from web.backend.app.scheduler import get_scheduler

    scheduler = get_scheduler()

    return {
        "status": "healthy",
        "scheduler_running": scheduler.running if scheduler else False,
        "scheduler_jobs": len(scheduler.get_jobs()) if scheduler else 0
    }


@app.get("/api/v1/")
async def api_info():
    """API version information."""
    return {
        "version": "v1",
        "endpoints": {
            "topics": "/api/v1/topics",
            "platforms": "/api/v1/platforms",
            "stats": "/api/v1/stats"
        }
    }
