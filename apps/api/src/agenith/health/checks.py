import redis as redis_lib
import structlog
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from agenith.storage.port import StoragePort

logger = structlog.get_logger()


def check_database(session_factory: "sessionmaker[Session]") -> bool:
    try:
        with session_factory() as session:
            session.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001 - health check must never raise, regardless of driver error type
        logger.warning("health_check_failed", dependency="database")
        return False


def check_redis(client: "redis_lib.Redis") -> bool:
    try:
        return bool(client.ping())
    except Exception:  # noqa: BLE001 - health check must never raise, regardless of client error type
        logger.warning("health_check_failed", dependency="redis")
        return False


def check_storage(storage: StoragePort) -> bool:
    try:
        return storage.ping()
    except Exception:  # noqa: BLE001 - StoragePort.ping() contract says it never raises, but defend anyway
        logger.warning("health_check_failed", dependency="storage")
        return False
