from datetime import date, datetime, time, timedelta, timezone

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import HistoryCallback, MenuCallback
from bot.entrypoints.telegram.render import render
from bot.entrypoints.telegram.texts import DISPLAY_TZ

router = Router(name="history")


def _day_bounds_utc(day: date) -> tuple[datetime, datetime]:
    """A calendar day in DISPLAY_TZ (Moscow), expressed as UTC — messages are
    stored in UTC, but "today"/"a day earlier" means Moscow's calendar, same
    as everywhere else timestamps are shown to admins/users."""
    start_local = datetime.combine(day, time.min, tzinfo=DISPLAY_TZ)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def register_handlers(router: Router, use_cases: UseCases) -> None:
    """"История переписок": browses a user's own sent-to-curator messages one
    calendar day at a time, newest day first. Only shown in the main menu at
    all once HistoryService.has_history() is true for that user.
    """

    async def _render_day(callback: CallbackQuery, day: date) -> None:
        start_utc, end_utc = _day_bounds_utc(day)
        telegram_id = callback.from_user.id
        messages = await use_cases.history_service.list_between(telegram_id, start_utc, end_utc)
        earlier = await use_cases.history_service.find_latest_before(telegram_id, start_utc)
        await render(callback, texts.history_day_text(day, messages), keyboards.history_keyboard(day, earlier is not None))

    @router.callback_query(MenuCallback.filter(F.action == "history"))
    async def open_history(callback: CallbackQuery) -> None:
        today = datetime.now(DISPLAY_TZ).date()
        await _render_day(callback, today)
        await callback.answer()

    @router.callback_query(HistoryCallback.filter(F.action == "earlier"))
    async def show_earlier_day(callback: CallbackQuery, callback_data: HistoryCallback) -> None:
        current_day = date.fromisoformat(callback_data.day)
        start_utc, _end_utc = _day_bounds_utc(current_day)
        earlier_message = await use_cases.history_service.find_latest_before(callback.from_user.id, start_utc)
        if earlier_message is None:
            await callback.answer(texts.NO_EARLIER_MESSAGES, show_alert=True)
            return

        earlier_day = earlier_message.created_at.astimezone(DISPLAY_TZ).date()
        await _render_day(callback, earlier_day)
        await callback.answer()
