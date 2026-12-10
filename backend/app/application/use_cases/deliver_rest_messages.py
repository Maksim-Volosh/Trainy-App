import logging
from datetime import datetime, timedelta

from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.rest_message_repository import IRestMessageRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork

_logger = logging.getLogger(__name__)


class DeliverRestMessages:
    """One pass of the bot worker: send what is due, delete what is not needed."""

    def __init__(
        self,
        messages: IRestMessageRepository,
        messenger: IMessenger,
        uow: IUnitOfWork,
        ttl_seconds: int,
    ) -> None:
        self._messages = messages
        self._messenger = messenger
        self._uow = uow
        self._ttl = timedelta(seconds=ttl_seconds)

    async def execute(self, now: datetime) -> None:
        for message in await self._messages.lock_due_to_send(now):
            try:
                sent = await self._messenger.send_rest_over(
                    message.telegram_id, message.exercise_name, message.set_number
                )
            except Exception:
                # A late reminder is useless: drop it rather than retry.
                _logger.warning("Rest message was not sent", exc_info=True)
                await self._messages.remove(message.id)
                continue
            await self._messages.mark_sent(message.id, sent, now)
        for message in await self._messages.lock_due_to_delete(now - self._ttl):
            assert message.message_id is not None
            try:
                await self._messenger.delete(message.telegram_id, message.message_id)
            except Exception:
                _logger.warning("Rest message was not deleted", exc_info=True)
            await self._messages.remove(message.id)
        await self._uow.commit()
