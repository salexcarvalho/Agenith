import asyncio
import logging

logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    logger.info("Agenith worker foundation started")
    while True:
        await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
