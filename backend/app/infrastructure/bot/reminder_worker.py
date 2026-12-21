import asyncio
import logging
from datetime import UTC, datetime

from app.core.container import Container
from app.infrastructure.bot.webapp import WebAppAddress

_logger = logging.getLogger(__name__)
_PAUSE_SECONDS = 60


async def run_reminder_worker(container: Container, address: WebAppAddress) -> None:
    while True:
        try:
            async with container.request_scope() as scope:
                await scope.send_reminders().execute(datetime.now(UTC), address.url)
            for language in ("ru", "en"):
                async with container.request_scope(language) as scope:
                    await scope.send_summaries().execute(datetime.now(UTC), address.url, language)
            async with container.request_scope() as scope:
                await scope.delete_inactive_users().execute(datetime.now(UTC), address.url)
            async with container.request_scope() as scope:
                await scope.send_feedback_to_owner().execute(datetime.now(UTC))
            async with container.request_scope() as scope:
                await scope.send_survey().execute(datetime.now(UTC), address.url)
            async with container.request_scope() as scope:
                await scope.send_survey_texts_to_owner().execute(datetime.now(UTC))
        except Exception:
            _logger.exception("Reminder and summary worker pass failed")
        await asyncio.sleep(_PAUSE_SECONDS)
