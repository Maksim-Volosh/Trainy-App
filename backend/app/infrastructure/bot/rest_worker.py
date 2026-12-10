import asyncio
import logging
from datetime import UTC, datetime

from app.core.container import Container

_logger = logging.getLogger(__name__)
_PAUSE_SECONDS = 1


async def run_rest_worker(container: Container) -> None:
    while True:
        try:
            async with container.request_scope() as scope:
                await scope.deliver_rest_messages().execute(datetime.now(UTC))
        except Exception:
            _logger.exception("Rest worker pass failed")
        await asyncio.sleep(_PAUSE_SECONDS)
