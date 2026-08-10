from __future__ import annotations

from datetime import datetime

from bot.domain.entities import ContactMessage
from bot.service_layer.unit_of_work import UnitOfWorkFactory


class HistoryService:
    """Message history for "write to us": what a user has sent the curator,
    browsable later by day. Day boundaries are the caller's concern (see
    bot/entrypoints/telegram/history.py) — this only ever deals in the UTC
    datetimes it's given, same as every other timestamp in the domain.
    """

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def record_message(self, telegram_id: int, text: str, from_admin: bool = False) -> None:
        async with self._uow_factory() as uow:
            await uow.contact_messages.add(ContactMessage(telegram_id=telegram_id, text=text, from_admin=from_admin))
            await uow.commit()

    async def has_history(self, telegram_id: int) -> bool:
        async with self._uow_factory() as uow:
            return await uow.contact_messages.has_any(telegram_id)

    async def list_between(self, telegram_id: int, start: datetime, end: datetime) -> list[ContactMessage]:
        async with self._uow_factory() as uow:
            return await uow.contact_messages.list_between(telegram_id, start, end)

    async def find_latest_before(self, telegram_id: int, before: datetime) -> ContactMessage | None:
        async with self._uow_factory() as uow:
            return await uow.contact_messages.find_latest_before(telegram_id, before)
