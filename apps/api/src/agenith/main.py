from fastapi import FastAPI

from agenith.agents.api.router import router as agents_router
from agenith.ai.api.router import router as ai_router
from agenith.approvals.api.router import router as approvals_router
from agenith.boards.api.router import router as boards_router
from agenith.brainstorm.api.router import router as brainstorm_router
from agenith.config import get_settings
from agenith.db.session import build_engine
from agenith.files.api.router import router as files_router
from agenith.health.router import build_ready_router
from agenith.health.router import router as health_router
from agenith.ideas.api.router import router as ideas_router
from agenith.identity.api.router import router as identity_router
from agenith.identity.api.router import users_router
from agenith.integrations.github.api.router import router as github_integration_router
from agenith.logging import configure_logging
from agenith.memberships.api.router import router as memberships_router
from agenith.notifications.api.router import router as notifications_router
from agenith.observability.correlation import CorrelationIdMiddleware
from agenith.observability.metrics import mount_metrics
from agenith.observability.otel_setup import configure_otel
from agenith.organizations.api.router import router as organizations_router
from agenith.projects.api.router import router as projects_router
from agenith.speckit.api.router import router as speckit_router
from agenith.storage.s3_adapter import S3StorageAdapter
from agenith.tasks.api.router import router as tasks_router
from agenith.workspaces.api.router import router as workspaces_router

settings = get_settings()
configure_logging(settings.AGENITH_ENV)

app = FastAPI(title="Agenith API", version="0.0.1")

_engine = build_engine(settings)
_storage = S3StorageAdapter(settings)

# Core observability (feature 021, FR-001-FR-003): correlation IDs and the metrics endpoint are
# always active, independent of the optional `observability` Compose profile. OTel instrumentation
# itself is also always-on — only its OTLP export is conditional (OTEL_EXPORTER_ENDPOINT).
app.add_middleware(CorrelationIdMiddleware)
mount_metrics(app)
configure_otel(app, settings)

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
app.include_router(ideas_router)
app.include_router(boards_router)
app.include_router(tasks_router)
app.include_router(files_router)
app.include_router(brainstorm_router)
app.include_router(ai_router)
app.include_router(agents_router)
app.include_router(approvals_router)
app.include_router(speckit_router)
app.include_router(github_integration_router)
app.include_router(notifications_router)
