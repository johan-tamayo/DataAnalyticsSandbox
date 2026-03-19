"""FastAPI application entry point"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    health,
    projects,
    sessions,
    files,
    websocket,
    versions,
    messages,
    artifacts,
    shared,
)
from app.config import settings

# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A language-based data science platform for running experiments",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix=settings.api_prefix, tags=["Health"])
app.include_router(projects.router, prefix=settings.api_prefix, tags=["Projects"])
app.include_router(sessions.router, prefix=settings.api_prefix, tags=["Sessions"])
app.include_router(files.router, prefix=settings.api_prefix, tags=["Files"])
app.include_router(messages.router, prefix=settings.api_prefix, tags=["Messages"])
app.include_router(artifacts.router, prefix=settings.api_prefix, tags=["Artifacts"])
app.include_router(versions.router, prefix=settings.api_prefix, tags=["Versions"])
app.include_router(shared.router, prefix=settings.api_prefix, tags=["Sharing"])
app.include_router(websocket.router, prefix=settings.api_prefix, tags=["WebSocket"])


@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    print(f"🚀 {settings.app_name} v{settings.app_version} starting up...")
    print("📝 Documentation available at: http://localhost:8000/docs")
    print(
        f"🗄️  Database: {settings.database_url.split('@')[-1] if '@' in settings.database_url else 'Not configured'}"
    )


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    from app.db import engine

    print(f"👋 {settings.app_name} shutting down...")
    print("🗄️  Closing database connections...")
    engine.dispose()
