from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import FallbackContactCallback
from bot.entrypoints.telegram.contact import notify_admins_of_message
from bot.entrypoints.telegram.render import render

router = Router(name="fallback")


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    """Catches plain text sent outside any menu/flow and offers to relay it
    to the curator, instead of silently doing nothing.

    aiogram tries routers in the order they're included on the dispatcher and
    stops at the first handler that matches; every FSM step (order collection,
    admin prompts, "write to us", ...) lives in a router registered earlier,
    so this only ever gets a message once nothing else claimed it. This
    router must stay LAST in main.py's registration order for that to hold —
    it has no state filter of its own, so nothing else about it limits when
    it fires.
    """

    @router.message(F.text)
    async def suggest_contact(message: Message, state: FSMContext) -> None:
        await state.update_data(pending_message=message.text)
        await message.answer(
            texts.SUGGEST_SEND_TO_CURATOR, reply_markup=keyboards.suggest_send_to_curator_keyboard(), parse_mode="HTML"
        )

    @router.callback_query(FallbackContactCallback.filter(F.action == "send"))
    async def send_to_curator(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
        data = await state.get_data()
        await state.clear()
        text = data.get("pending_message")

        if text:
            await notify_admins_of_message(bot, admin_ids, callback.from_user, text)
            await use_cases.history_service.record_message(callback.from_user.id, text)
            await render(callback, texts.CONTACT_MESSAGE_SENT, keyboards.back_to_main_keyboard())
        await callback.answer()

    @router.callback_query(FallbackContactCallback.filter(F.action == "dismiss"))
    async def dismiss(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(callback.from_user.id)
        await render(callback, texts.WELCOME_TEXT, keyboards.main_menu_keyboard(groups, show_history))
        await callback.answer()
