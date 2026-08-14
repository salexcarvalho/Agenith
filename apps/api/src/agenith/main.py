from fastapi import FastAPI

from agenith.config import get_settings
from agenith.db.session import build_engine
from agenith.health.router import build_ready_router
from agenith.health.router import router as health_router
from agenith.identity.api.router import router as identity_router
from agenith.logging import configure_logging
from agenith.storage.s3_adapter import S3StorageAdapter

settings = get_settings()
configure_logging(settings.AGENITH_ENV)

app = FastAPI(title="Agenith API", version="0.0.1")

_engine = build_engine(settings)
_storage = S3StorageAdapter(settings)

app.include_router(health_router)
app.include_router(build_ready_router(settings, _engine, _storage))
app.include_router(identity_router)
