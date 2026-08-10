"""Shared helper for re-rendering a screen in place after a callback.

`/start` may be a photo message (course banner) while every other screen is
plain text — `Message.edit_text` errors out on a photo message (its caption
needs `edit_caption`), so this picks the right call, falling back to
delete+resend when neither applies.
"""

from __future__ import annotations

import asyncio

from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


async def render(callback: CallbackQuery, text: str, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    message = callback.message
    if message.photo:
        await message.delete()
        await message.answer(text, reply_markup=reply_markup, parse_mode="HTML")
    else:
        await message.edit_text(text, reply_markup=reply_markup, parse_mode="HTML")


_pending_reveals: dict[int, asyncio.Task[None]] = {}


async def reveal(
    callback: CallbackQuery,
    sticker_id: str,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    delay: float = 0.4,
) -> None:
    """Plays `sticker_id` as a brief flourish, then deletes it and reveals
    the real content in its place. `delay` should roughly match the
    sticker's own animation length — long enough to let it play once,
    short enough that it reads as a loading beat, not a stall.

    A sticker message can't be turned into a text message via edit_text (the
    two are different message types to the Bot API), so this sends the
    sticker as its own throwaway message alongside the real one, rather than
    editing the sticker in place — that's why it's deleted explicitly instead
    of being edited away like the plain-text version this replaced.

    If the user taps another card before this one finishes playing, the
    stale reveal is cancelled and *awaited* (its sticker cleaned up) before
    the new one is sent — cancelling alone only schedules the teardown, so
    without waiting for it the new sticker could go out while the old one
    was still on screen, which is what actually made this look like the
    animation was continuing instead of restarting from frame one.
    """
    chat_id = callback.message.chat.id
    stale = _pending_reveals.get(chat_id)
    if stale is not None and not stale.done():
        stale.cancel()
        try:
            await stale
        except asyncio.CancelledError:
            pass

    async def _play() -> None:
        sticker_message = await callback.message.answer_sticker(sticker_id)
        try:
            await asyncio.sleep(delay)
        finally:
            try:
                await sticker_message.delete()
            except TelegramAPIError:
                pass
        await render(callback, text, reply_markup)

    task = asyncio.create_task(_play())
    _pending_reveals[chat_id] = task
    try:
        await task
    except asyncio.CancelledError:
        pass


async def try_delete(message: Message) -> None:
    """Best-effort cleanup for command messages (e.g. /start, /myid) so the
    chat doesn't accumulate them. Silently does nothing if Telegram refuses
    (e.g. bot lacks delete rights in that chat type)."""
    try:
        await message.delete()
    except TelegramAPIError:
        pass
