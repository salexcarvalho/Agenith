import redis as redis_lib
from fastapi import APIRouter, Response

from agenith.config import Settings
from agenith.db.session import build_session_factory
from agenith.health import checks
from agenith.storage.port import StoragePort

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def health_live() -> dict[str, str]:
    return {"status": "ok"}


def build_ready_router(settings: Settings, engine, storage: StoragePort) -> APIRouter:
    ready_router = APIRouter(tags=["health"])
    session_factory = build_session_factory(engine)
    # Built once at startup from Settings; check_redis() only ever sees this client,
    # never the raw REDIS_URL (which may embed credentials).
    redis_client = redis_lib.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)

    @ready_router.get("/health/ready")
    async def health_ready(response: Response) -> dict[str, object]:
        results = {
            "database": "ok" if checks.check_database(session_factory) else "error",
            "redis": "ok" if checks.check_redis(redis_client) else "error",
            "storage": "ok" if checks.check_storage(storage) else "error",
        }
        all_ok = all(value == "ok" for value in results.values())
        response.status_code = 200 if all_ok else 503
        return {"status": "ok" if all_ok else "degraded", "checks": results}

    return ready_router
