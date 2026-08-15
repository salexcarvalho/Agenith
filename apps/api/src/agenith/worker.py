import asyncio
import logging

import structlog

from agenith.config import get_settings
from agenith.logging import configure_logging
from agenith.observability.correlation import execution_context, new_correlation_id
from agenith.observability.otel_setup import configure_otel_worker

logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.AGENITH_ENV)
    configure_otel_worker(settings)
    logging.basicConfig(level=logging.INFO)
    logger.info("Agenith worker foundation started")

    # feature 021 FR-010: work that does not originate from an inbound API request still gets a
    # fresh correlation ID for its own unit of work — no real job queue exists yet (this loop is
    # still the 012-era foundation stub), but the pattern any future job entry point must follow
    # is established here: one correlation ID per unit of work, self-generated when there is no
    # inbound request to inherit one from.
    log = structlog.get_logger()
    while True:
        with execution_context(job_correlation_id=new_correlation_id()):
            log.info("worker_heartbeat")
        await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
