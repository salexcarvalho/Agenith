from fastapi import FastAPI

from agenith.config import get_settings
from agenith.db.session import build_engine
from agenith.health.router import build_ready_router
from agenith.health.router import router as health_router
from agenith.identity.api.router import router as identity_router
from agenith.identity.api.router import users_router
from agenith.logging import configure_logging
from agenith.memberships.api.router import router as memberships_router
from agenith.organizations.api.router import router as organizations_router
from agenith.projects.api.router import router as projects_router
from agenith.storage.s3_adapter import S3StorageAdapter
from agenith.workspaces.api.router import router as workspaces_router

settings = get_settings()
configure_logging(settings.AGENITH_ENV)

app = FastAPI(title="Agenith API", version="0.0.1")

_engine = build_engine(settings)
_storage = S3StorageAdapter(settings)

app.include_router(health_router)
app.include_router(build_ready_router(settings, _engine, _storage))
app.include_router(identity_router)
app.include_router(users_router)

# Wire tenancy modules (organizations, workspaces, projects)
# Populated incrementally by each user story
app.include_router(organizations_router)
app.include_router(workspaces_router)
app.include_router(projects_router)
app.include_router(memberships_router)
