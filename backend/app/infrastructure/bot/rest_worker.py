import asyncio
import logging
from datetime import UTC, datetime

from app.core.container import Container
from app.domain.interfaces.messenger import IMessenger

_logger = logging.getLogger(__name__)
_PAUSE_SECONDS = 1


async def run_rest_worker(container: Container, messenger: IMessenger) -> None:
    while True:
        try:
            async with container.request_scope() as scope:
                await scope.deliver_rest_messages(messenger).execute(datetime.now(UTC))
        except Exception:
            _logger.exception("Rest worker pass failed")
        await asyncio.sleep(_PAUSE_SECONDS)
