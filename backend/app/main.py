
from fastapi import FastAPI

from app.api.github import router as github_router
from app.config import get_settings
from app.api.repositories import router as repositories_router
from app.api.workflows import router as workflows_router
from app.db.database import Base, engine
from app.db import models  # Registers database models with Base

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Multi-agent AI software engineering assistant",
    version="0.2.0",
    debug=settings.debug,
)

@app.on_event("startup")
def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)

app.include_router(
    github_router,
    prefix=settings.api_prefix,
)
app.include_router(
    repositories_router,
    prefix=settings.api_prefix,
)
app.include_router(
    workflows_router,
    prefix=settings.api_prefix,
)

@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "app": settings.app_name,
        "environment": settings.app_env,
    }


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "message": "Welcome to PatchPilot API",
        "docs": "/docs",
    }
