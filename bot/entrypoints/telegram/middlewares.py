from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, Update

from bot.entrypoints.telegram import texts
from bot.service_layer.use_cases import RegisterUserCommand, RegisterUserUseCase


class TouchUserMiddleware(BaseMiddleware):
    """Upserts the user + touches `last_seen_at` on every update (message or
    callback query), so "who was last in the bot" reflects real activity —
    not just /start. `event_from_user` is aiogram's own convenience field:
    present uniformly for any update type that has a sender.

    Also enforces bans here, in one place, ahead of every router: a banned
    user's updates never reach a handler at all. `_seen_ban_message` tracks
    who's already had the first heads-up so repeat attempts get the joke
    instead — per bot process, same as every other in-memory tracker here.
    """

    def __init__(self, register_user: RegisterUserUseCase) -> None:
        self._register_user = register_user
        self._seen_ban_message: set[int] = set()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is not None and not user.is_bot:
            record = await self._register_user.execute(
                RegisterUserCommand(telegram_id=user.id, full_name=user.full_name, username=user.username)
            )
            if record.is_banned:
                await self._reply_banned(event, user.id)
                return None
        return await handler(event, data)

    async def _reply_banned(self, update: Update, telegram_id: int) -> None:
        # `update` is the Update *wrapper* (this middleware sits on
        # dp.update, ahead of every router) — the actual Message/CallbackQuery
        # is whichever of its fields is set, exposed via `.event`.
        text = texts.BANNED_REPEAT_TEXT if telegram_id in self._seen_ban_message else texts.BANNED_FIRST_TEXT
        self._seen_ban_message.add(telegram_id)

        inner = update.event
        if isinstance(inner, CallbackQuery):
            await inner.answer()
            if inner.message is not None:
                await inner.message.answer(text)
        elif isinstance(inner, Message):
            await inner.answer(text)
